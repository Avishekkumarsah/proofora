const { expect } = require("chai");
const { ethers } = require("hardhat");
const crypto = require("crypto");

describe("VerityProvenance", function () {
  it("anchors and verifies single commitments and Merkle root proofs", async function () {
    const VerityProvenance = await ethers.getContractFactory("VerityProvenance");
    const contract = await VerityProvenance.deploy();
    await contract.waitForDeployment();

    const c1 = "0x" + crypto.createHash("sha256").update("asset-1").digest("hex");
    const c2 = "0x" + crypto.createHash("sha256").update("asset-2").digest("hex");

    await contract.anchorCommitment(c1, "VERITY-ASSET-0001");
    const [exists, assetUuid] = await contract.verifyCommitment(c1);
    expect(exists).to.equal(true);
    expect(assetUuid).to.equal("VERITY-ASSET-0001");

    const b1 = Buffer.from(c1.slice(2), "hex");
    const b2 = Buffer.from(c2.slice(2), "hex");
    const pair = Buffer.compare(b1, b2) <= 0 ? Buffer.concat([b1, b2]) : Buffer.concat([b2, b1]);
    const root = "0x" + crypto.createHash("sha256").update(pair).digest("hex");

    await contract.anchorMerkleRoot(root, 2, "BATCH-001");
    const [valid] = await contract.verifyMerkleProof(root, c1, [c2]);
    expect(valid).to.equal(true);
  });
});
