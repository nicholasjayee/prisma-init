// src/index.ts

import { config } from "dotenv";
config();

import { PrismaClient } from "@prisma/client";

const prisma = new PrismaClient();

async function main() {
  console.log("--- Database Connection Established ---");

  // FIX 1: Filter out keys starting with '_' as well as '$'
  const modelKeys = Object.keys(prisma).filter(
    (key) => !key.startsWith("$") && !key.startsWith("_")
  );

  console.log(`\n--- Fetching Data from Potential Models ---`);

  if (modelKeys.length === 0) {
    console.log(
      "Error: No models found on the Prisma client. Did you run 'prisma generate'?"
    );
    return;
  }

  // Iterate over each discovered key
  for (const modelKey of modelKeys) {
    const modelClient = (prisma as any)[modelKey];

    // FIX 2: Safety Check
    // Ensure the property actually has a findMany function before we try to use it.
    // This filters out 'constructor' or other random properties.
    if (!modelClient || typeof modelClient.findMany !== "function") {
      continue; // Skip this iteration quietly
    }

    console.log(`\n==============================================`);
    console.log(`=== MODEL: ${modelKey.toUpperCase()} ===`);
    console.log(`==============================================`);

    // Attempt to fetch all records for the model
    try {
      const records = await modelClient.findMany({});

      if (records.length > 0) {
        console.log(`✅ Found ${records.length} records in '${modelKey}'.`);
        console.dir(records, { depth: 3 });
      } else {
        console.log(`--- No records found in '${modelKey}' ---`);
      }
    } catch (e) {
      console.error(`--- FAILED to fetch data for '${modelKey}' ---`);
      console.error("Reason:", (e as Error).message);
    }
  }
}

main()
  .catch((e) => {
    console.error("An error occurred during database operations:", e);
    process.exit(1);
  })
  .finally(async () => {
    await prisma.$disconnect();
    console.log("\n--- Disconnected from Database ---");
  });
