// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title VerityProvenance
 * @dev Cryptographic commitment anchoring for digital content provenance.
 * Stores privacy-preserving hash commitments and timestamped proofs without storing sensitive personal data.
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

    address public owner;
    uint256 public totalAnchored;

    // commitment => AnchorRecord
    mapping(bytes32 => AnchorRecord) private records;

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

    modifier onlyOwner() {
        require(msg.sender == owner, "VerityProvenance: caller is not the owner");
        _;
    }

    constructor() {
        owner = msg.sender;
        totalAnchored = 0;
    }

    /**
     * @dev Anchor a new cryptographic commitment for an asset.
     * @param commitment 32-byte cryptographic digest (e.g. SHA-256 or Keccak-256).
     * @param assetUuid Public VERITY asset identifier (e.g. VERITY-ASSET-xxxx).
     */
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

        emit ContentAnchored(
            commitment,
            assetUuid,
            msg.sender,
            block.timestamp,
            block.number
        );
    }

    /**
     * @dev Anchor a revision version linked to an existing parent commitment.
     */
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

        emit VersionAnchored(
            newCommitment,
            parentCommitment,
            assetUuid,
            msg.sender,
            block.timestamp
        );
    }

    /**
     * @dev Permissionless verification of a cryptographic commitment.
     */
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
        return (
            r.exists,
            r.assetUuid,
            r.registrant,
            r.timestamp,
            r.blockNumber,
            r.parentCommitment
        );
    }
}

