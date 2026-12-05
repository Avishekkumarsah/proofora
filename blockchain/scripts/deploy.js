const hre = require("hardhat");

async function main() {
  const VerityProvenance = await hre.ethers.getContractFactory("VerityProvenance");
  const contract = await VerityProvenance.deploy();
  await contract.waitForDeployment();
  const address = await contract.getAddress();
  console.log("VerityProvenance deployed to:", address);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
