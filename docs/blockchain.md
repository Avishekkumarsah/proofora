# VERITY - Blockchain & Smart Contract Architecture

## 1. Overview
The VERITY blockchain integration anchors privacy-preserving cryptographic commitments to an EVM-compatible smart contract (`VerityProvenance.sol`).

## 2. On-Chain Data Minimization
The smart contract **never** stores:
- Original media or document files.
- Personal identity data or passwords.
- Confidential document text or metadata.

It exclusively records:
- `bytes32 commitment`: SHA-256 / Keccak256 digest of `(asset_uuid, sha256, version_number, owner_id)`.
- `string assetUuid`: Public VERITY asset identifier (e.g. `VERITY-ASSET-XXXX`).
- `address registrant`: Ethereum address submitting the transaction.
- `uint256 timestamp`: Block timestamp.
- `uint256 blockNumber`: Block height.
- `bytes32 parentCommitment`: Link to parent version commitment (if revision).

## 3. Smart Contract Functions
```solidity
function anchorCommitment(bytes32 commitment, string calldata assetUuid) external;
function anchorVersionCommitment(bytes32 newCommitment, bytes32 parentCommitment, string calldata assetUuid) external;
function verifyCommitment(bytes32 commitment) external view returns (bool exists, string memory assetUuid, address registrant, uint256 timestamp, uint256 blockNumber, bytes32 parentCommitment);
```

## 4. Independent Verification
Anyone can verify a commitment independently by calling `verifyCommitment(commitment)` on the smart contract or using the `/api/v1/blockchain/verify` endpoint. Verification confirms mathematical presence and block height without trusting a centralized database.

