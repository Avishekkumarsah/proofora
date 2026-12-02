import io
import os
import zlib
import json
import secrets
from typing import Tuple, Optional, Dict, Any
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
from scipy.fftpack import dct, idct
from app.core.config import settings


class WatermarkEngine:
    MAGIC_HEADER = "VRT1"
    STEG_MAGIC = b"VRTSTEG"

    # --- 1. DCT-Domain Invisible Watermarking ---

    def _string_to_bits(self, data_str: str) -> list:
        # Prepend magic header + length byte + payload + crc8
        payload_bytes = data_str.encode("utf-8")
        header_bytes = self.MAGIC_HEADER.encode("utf-8")
        length_byte = bytes([len(payload_bytes)])
        crc_byte = bytes([zlib.crc32(payload_bytes) & 0xFF])
        full_packet = header_bytes + length_byte + payload_bytes + crc_byte

        bits = []
        for byte in full_packet:
            for i in range(7, -1, -1):
                bits.append((byte >> i) & 1)
        return bits

    def _bits_to_string(self, bits: list) -> Optional[str]:
        if len(bits) < 48:
            return None
        byte_vals = []
        for i in range(0, len(bits) - 7, 8):
            val = 0
            for b in bits[i:i + 8]:
                val = (val << 1) | b
            byte_vals.append(val)

        packet_bytes = bytes(byte_vals)
        header_len = len(self.MAGIC_HEADER)
        if not packet_bytes.startswith(self.MAGIC_HEADER.encode("utf-8")):
            return None

        if len(packet_bytes) < header_len + 2:
            return None

        payload_len = packet_bytes[header_len]
        if len(packet_bytes) < header_len + 1 + payload_len + 1:
            return None

        payload = packet_bytes[header_len + 1:header_len + 1 + payload_len]
        expected_crc = packet_bytes[header_len + 1 + payload_len]
        actual_crc = zlib.crc32(payload) & 0xFF

        if expected_crc != actual_crc:
            return None

        try:
            return payload.decode("utf-8")
        except Exception:
            return None

    def embed_dct_watermark(self, image: Image.Image, payload_str: str, alpha: float = 32.0) -> Image.Image:
        """
        Embed an authenticated payload string into image luminance using mid-frequency 2D DCT.
        Yields high visual transparency and resilience to compression.
        """
        rgb_img = image.convert("RGB")
        img_arr = np.array(rgb_img, dtype=np.float32)

        # Convert RGB to YCbCr
        y = 0.299 * img_arr[:, :, 0] + 0.587 * img_arr[:, :, 1] + 0.114 * img_arr[:, :, 2]
        cb = -0.168736 * img_arr[:, :, 0] - 0.331264 * img_arr[:, :, 1] + 0.5 * img_arr[:, :, 2]
        cr = 0.5 * img_arr[:, :, 0] - 0.418688 * img_arr[:, :, 1] - 0.081312 * img_arr[:, :, 2]

        h, w = y.shape
        bits = self._string_to_bits(payload_str)
        num_bits = len(bits)

        block_size = 8
        blocks_y = h // block_size
        blocks_x = w // block_size
        total_blocks = blocks_y * blocks_x

        if num_bits > total_blocks:
            raise ValueError(f"Image resolution {w}x{h} insufficient for watermark length ({num_bits} blocks required, {total_blocks} available).")

        bit_idx = 0
        y_mod = y.copy()

        # Embed into mid-frequency coefficients (3,4) and (4,3)
        for by in range(blocks_y):
            for bx in range(blocks_x):
                if bit_idx >= num_bits:
                    break
                block = y_mod[by * 8:(by + 1) * 8, bx * 8:(bx + 1) * 8]
                d = dct(dct(block, axis=0, norm="ortho"), axis=1, norm="ortho")

                bit = bits[bit_idx]
                c1 = d[3, 4]
                c2 = d[4, 3]

                if bit == 1:
                    if c1 < c2 + alpha:
                        d[3, 4] = c2 + alpha
                else:
                    if c2 < c1 + alpha:
                        d[4, 3] = c1 + alpha

                # Inverse DCT
                inv_block = idct(idct(d, axis=1, norm="ortho"), axis=0, norm="ortho")
                y_mod[by * 8:(by + 1) * 8, bx * 8:(bx + 1) * 8] = inv_block
                bit_idx += 1
            if bit_idx >= num_bits:
                break

        # Reconstruct RGB
        r_mod = y_mod + 1.402 * cr
        g_mod = y_mod - 0.344136 * cb - 0.714136 * cr
        b_mod = y_mod + 1.772 * cb

        rgb_mod = np.stack([r_mod, g_mod, b_mod], axis=-1)
        rgb_mod = np.clip(rgb_mod, 0, 255).astype(np.uint8)

        return Image.fromarray(rgb_mod, "RGB")

    def extract_dct_watermark(self, image: Image.Image) -> Optional[str]:
        """Extract embedded DCT watermark payload from image."""
        try:
            rgb_img = image.convert("RGB")
            img_arr = np.array(rgb_img, dtype=np.float32)
            y = 0.299 * img_arr[:, :, 0] + 0.587 * img_arr[:, :, 1] + 0.114 * img_arr[:, :, 2]

            h, w = y.shape
            blocks_y = h // 8
            blocks_x = w // 8

            bits = []
            max_check = min(blocks_y * blocks_x, 1024)

            for by in range(blocks_y):
                for bx in range(blocks_x):
                    if len(bits) >= max_check:
                        break
                    block = y[by * 8:(by + 1) * 8, bx * 8:(bx + 1) * 8]
                    d = dct(dct(block, axis=0, norm="ortho"), axis=1, norm="ortho")
                    c1 = d[3, 4]
                    c2 = d[4, 3]
                    bits.append(1 if c1 > c2 else 0)
                if len(bits) >= max_check:
                    break

            return self._bits_to_string(bits)
        except Exception:
            return None

    # --- 2. Visible Watermarking ---

    def embed_visible_watermark(
        self,
        image: Image.Image,
        text: str = "VERITY PROTECTED",
        opacity: float = 0.35,
        font_size: int = 28,
        color_hex: str = "#00E5FF",
        position: str = "bottom_right"
    ) -> Image.Image:
        """Apply configurable semi-transparent visible watermark overlay."""
        base = image.convert("RGBA")
        overlay = Image.new("RGBA", base.size, (255, 255, 255, 0))
        draw = ImageDraw.Draw(overlay)

        # Parse color hex
        c = color_hex.lstrip("#")
        r = int(c[0:2], 16) if len(c) >= 6 else 0
        g = int(c[2:4], 16) if len(c) >= 6 else 229
        b = int(c[4:6], 16) if len(c) >= 6 else 255
        alpha = int(255 * min(max(opacity, 0.05), 1.0))
        fill_color = (r, g, b, alpha)

        try:
            font = ImageFont.load_default()
        except Exception:
            font = None

        w, h = base.size

        if position == "tiled":
            step_x = 240
            step_y = 120
            for y_pos in range(40, h, step_y):
                for x_pos in range(30, w, step_x):
                    draw.text((x_pos, y_pos), text, fill=fill_color, font=font)
        else:
            # Simple text bounding calculation
            txt_w = len(text) * 8
            txt_h = 16

            if position == "center":
                x = max(10, (w - txt_w) // 2)
                y = max(10, (h - txt_h) // 2)
            elif position == "top_left":
                x = 20
                y = 20
            else:  # bottom_right
                x = max(10, w - txt_w - 30)
                y = max(10, h - txt_h - 30)

            # Draw subtle background pill for contrast
            draw.rectangle([x - 8, y - 4, x + txt_w + 8, y + txt_h + 4], fill=(11, 19, 43, int(alpha * 0.7)))
            draw.text((x, y), text, fill=fill_color, font=font)

        watermarked = Image.alpha_composite(base, overlay)
        return watermarked.convert("RGB")

    # --- 3. LSB Steganography ---

    def embed_lsb_steganography(self, image: Image.Image, secret_text: str) -> Image.Image:
        """
        Embed secret payload into LSB of lossless PNG image.
        Includes magic header, length byte, and CRC32 check.
        Fragile under lossy JPEG compression as documented.
        """
        rgb_img = image.convert("RGB")
        img_arr = np.array(rgb_img, dtype=np.uint8)

        payload_bytes = secret_text.encode("utf-8")
        crc = zlib.crc32(payload_bytes)
        packet = self.STEG_MAGIC + len(payload_bytes).to_bytes(4, "big") + payload_bytes + crc.to_bytes(4, "big")

        total_bits = len(packet) * 8
        available_bits = img_arr.size  # h * w * 3

        if total_bits > available_bits:
            raise ValueError(f"Steganography payload too large: requires {total_bits} bits, image only supports {available_bits} bits.")

        flat = img_arr.flatten().copy()
        bit_idx = 0
        for byte in packet:
            for b in range(7, -1, -1):
                bit = (byte >> b) & 1
                flat[bit_idx] = int(flat[bit_idx] & 0xFE) | bit
                bit_idx += 1

        mod_arr = flat.reshape(img_arr.shape)
        return Image.fromarray(mod_arr, "RGB")

    def extract_lsb_steganography(self, image: Image.Image) -> Optional[str]:
        """Extract and verify LSB steganographic payload."""
        try:
            rgb_img = image.convert("RGB")
            img_arr = np.array(rgb_img, dtype=np.uint8)
            flat = img_arr.flatten()

            # Read magic header
            magic_len = len(self.STEG_MAGIC) * 8
            magic_bits = flat[:magic_len]
            magic_bytes = []
            for i in range(0, magic_len, 8):
                val = 0
                for bit in magic_bits[i:i + 8]:
                    val = (val << 1) | int(bit & 1)
                magic_bytes.append(val)

            if bytes(magic_bytes) != self.STEG_MAGIC:
                return None

            # Read 4-byte payload length
            len_start = magic_len
            len_bits = flat[len_start:len_start + 32]
            p_len = 0
            for bit in len_bits:
                p_len = (p_len << 1) | int(bit & 1)

            if p_len <= 0 or p_len > (len(flat) // 8):
                return None

            # Read payload bytes
            payload_start = len_start + 32
            payload_bits = flat[payload_start:payload_start + (p_len * 8)]
            payload_bytes = []
            for i in range(0, p_len * 8, 8):
                val = 0
                for bit in payload_bits[i:i + 8]:
                    val = (val << 1) | int(bit & 1)
                payload_bytes.append(val)
            raw_payload = bytes(payload_bytes)

            # Read 4-byte CRC
            crc_start = payload_start + (p_len * 8)
            crc_bits = flat[crc_start:crc_start + 32]
            expected_crc = 0
            for bit in crc_bits:
                expected_crc = (expected_crc << 1) | int(bit & 1)

            if zlib.crc32(raw_payload) != expected_crc:
                return None

            return raw_payload.decode("utf-8")
        except Exception:
            return None


watermark_engine = WatermarkEngine()
