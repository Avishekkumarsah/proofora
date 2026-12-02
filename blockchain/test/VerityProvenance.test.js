const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("VerityProvenance Smart Contract", function () {
  let verity;
  let owner;
  let registrant;
  let testCommitment;

  beforeEach(async function () {
    [owner, registrant] = await ethers.getSigners();
    const VerityFactory = await ethers.getContractFactory("VerityProvenance");
    verity = await VerityFactory.deploy();
    await verity.waitForDeployment();

    testCommitment = ethers.keccak256(ethers.toUtf8Bytes("VERITY_TEST_ASSET_HASH_01"));
  });

  it("should deploy with initial zero anchored count", async function () {
    expect(await verity.totalAnchored()).to.equal(0);
  });

  it("should successfully anchor a new commitment and emit ContentAnchored event", async function () {
    await expect(
      verity.connect(registrant).anchorCommitment(testCommitment, "VERITY-ASSET-0001")
    )
      .to.emit(verity, "ContentAnchored")
      .withArgs(
        testCommitment,
        "VERITY-ASSET-0001",
        registrant.address,
        await ethers.provider.getBlock("latest").then(b => b.timestamp + 1),
        await ethers.provider.getBlock("latest").then(b => b.number + 1)
      );

    expect(await verity.totalAnchored()).to.equal(1);

    const record = await verity.verifyCommitment(testCommitment);
    expect(record.exists).to.be.true;
    expect(record.assetUuid).to.equal("VERITY-ASSET-0001");
    expect(record.registrant).to.equal(registrant.address);
  });

  it("should reject duplicate commitment anchoring", async function () {
    await verity.connect(registrant).anchorCommitment(testCommitment, "VERITY-ASSET-0001");

    await expect(
      verity.connect(registrant).anchorCommitment(testCommitment, "VERITY-ASSET-0001")
    ).to.be.revertedWith("VerityProvenance: commitment already anchored");
  });

  it("should support anchoring a linked revision version", async function () {
    await verity.connect(registrant).anchorCommitment(testCommitment, "VERITY-ASSET-0001");

    const v2Commitment = ethers.keccak256(ethers.toUtf8Bytes("VERITY_TEST_ASSET_HASH_V2"));

    await expect(
      verity.connect(registrant).anchorVersionCommitment(v2Commitment, testCommitment, "VERITY-ASSET-0001")
    ).to.emit(verity, "VersionAnchored");

    const v2Record = await verity.verifyCommitment(v2Commitment);
    expect(v2Record.exists).to.be.true;
    expect(v2Record.parentCommitment).to.equal(testCommitment);
  });

  it("should return false for unanchored commitment query", async function () {
    const unknownCommitment = ethers.keccak256(ethers.toUtf8Bytes("UNKNOWN_HASH"));
    const record = await verity.verifyCommitment(unknownCommitment);
    expect(record.exists).to.be.false;
  });
});

