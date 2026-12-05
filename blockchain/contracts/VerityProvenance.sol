// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title VerityProvenance
 * @dev Privacy-preserving cryptographic commitment and Merkle root registry for VERITY.
 * Never stores files or personal identity data; only 32-byte SHA-256 commitments and Merkle roots.
 */
contract VerityProvenance {
    struct AnchorRecord {
        bytes32 commitment;
        string assetUuid;
        address registrant;
        uint256 timestamp;
        uint256 blockNumber;
        bytes32 parentCommitment;
        bool exists;
    }

    struct MerkleBatch {
        bytes32 merkleRoot;
        uint256 leafCount;
        string batchId;
        address registrant;
        uint256 timestamp;
        uint256 blockNumber;
        bool exists;
    }

    address public owner;
    uint256 public totalAnchored;
    uint256 public totalBatches;

    mapping(bytes32 => AnchorRecord) private records;
    mapping(bytes32 => MerkleBatch) private merkleBatches;

    event ContentAnchored(
        bytes32 indexed commitment,
        string assetUuid,
        address indexed registrant,
        uint256 timestamp,
        uint256 blockNumber
    );

    event VersionAnchored(
        bytes32 indexed newCommitment,
        bytes32 indexed parentCommitment,
        string assetUuid,
        address indexed registrant,
        uint256 timestamp
    );

    event MerkleRootAnchored(
        bytes32 indexed merkleRoot,
        uint256 leafCount,
        string batchId,
        address indexed registrant,
        uint256 timestamp,
        uint256 blockNumber
    );

    constructor() {
        owner = msg.sender;
        totalAnchored = 0;
        totalBatches = 0;
    }

    function anchorCommitment(bytes32 commitment, string calldata assetUuid) external {
        require(commitment != bytes32(0), "VerityProvenance: invalid zero commitment");
        require(!records[commitment].exists, "VerityProvenance: commitment already anchored");

        records[commitment] = AnchorRecord({
            commitment: commitment,
            assetUuid: assetUuid,
            registrant: msg.sender,
            timestamp: block.timestamp,
            blockNumber: block.number,
            parentCommitment: bytes32(0),
            exists: true
        });

        totalAnchored += 1;
        emit ContentAnchored(commitment, assetUuid, msg.sender, block.timestamp, block.number);
    }

    function anchorVersionCommitment(
        bytes32 newCommitment,
        bytes32 parentCommitment,
        string calldata assetUuid
    ) external {
        require(newCommitment != bytes32(0), "VerityProvenance: invalid zero commitment");
        require(!records[newCommitment].exists, "VerityProvenance: commitment already anchored");
        require(records[parentCommitment].exists, "VerityProvenance: parent commitment not found");

        records[newCommitment] = AnchorRecord({
            commitment: newCommitment,
            assetUuid: assetUuid,
            registrant: msg.sender,
            timestamp: block.timestamp,
            blockNumber: block.number,
            parentCommitment: parentCommitment,
            exists: true
        });

        totalAnchored += 1;
        emit VersionAnchored(newCommitment, parentCommitment, assetUuid, msg.sender, block.timestamp);
    }

    function anchorMerkleRoot(
        bytes32 merkleRoot,
        uint256 leafCount,
        string calldata batchId
    ) external {
        require(merkleRoot != bytes32(0), "VerityProvenance: invalid zero root");
        require(leafCount > 0, "VerityProvenance: empty batch");
        require(!merkleBatches[merkleRoot].exists, "VerityProvenance: Merkle root already anchored");

        merkleBatches[merkleRoot] = MerkleBatch({
            merkleRoot: merkleRoot,
            leafCount: leafCount,
            batchId: batchId,
            registrant: msg.sender,
            timestamp: block.timestamp,
            blockNumber: block.number,
            exists: true
        });

        totalBatches += 1;
        emit MerkleRootAnchored(merkleRoot, leafCount, batchId, msg.sender, block.timestamp, block.number);
    }

    function verifyCommitment(bytes32 commitment)
        external
        view
        returns (
            bool exists,
            string memory assetUuid,
            address registrant,
            uint256 timestamp,
            uint256 blockNumber,
            bytes32 parentCommitment
        )
    {
        AnchorRecord memory r = records[commitment];
        return (r.exists, r.assetUuid, r.registrant, r.timestamp, r.blockNumber, r.parentCommitment);
    }

    function verifyMerkleProof(
        bytes32 merkleRoot,
        bytes32 leaf,
        bytes32[] calldata proof
    ) external view returns (bool valid, uint256 timestamp, uint256 blockNumber) {
        MerkleBatch memory batch = merkleBatches[merkleRoot];
        if (!batch.exists) {
            return (false, 0, 0);
        }
        bytes32 computedHash = leaf;
        for (uint256 i = 0; i < proof.length; i++) {
            bytes32 proofElement = proof[i];
            if (computedHash <= proofElement) {
                computedHash = sha256(abi.encodePacked(computedHash, proofElement));
            } else {
                computedHash = sha256(abi.encodePacked(proofElement, computedHash));
            }
        }
        return (computedHash == merkleRoot, batch.timestamp, batch.blockNumber);
    }
}
