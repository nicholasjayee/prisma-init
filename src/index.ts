// src/index.ts

import { config } from "dotenv";
config();

import { PrismaClient } from "@prisma/client";

const prisma = new PrismaClient();

async function main() {
  console.log("--- Database Connection Established ---");

  // Get the model keys dynamically by filtering out internal Prisma methods (which start with $)
  // Note: We use 'any' to dynamically access the model property on the Prisma client.
  const modelKeys = Object.keys(prisma).filter((key) => !key.startsWith("$"));

  console.log(`\n--- Fetching Data from ${modelKeys.length} Models ---`);

  if (modelKeys.length === 0) {
    console.log(
      "Error: No models found on the Prisma client. Did you run 'prisma generate'?"
    );
    return;
  }

  // Iterate over each discovered model
  for (const modelKey of modelKeys) {
    console.log(`\n==============================================`);
    console.log(`=== MODEL: ${modelKey.toUpperCase()} ===`);
    console.log(`==============================================`);

    const modelClient = (prisma as any)[modelKey];

    // Attempt to fetch all records for the model
    try {
      // Use findMany, which should work for all standard models
      const records = await modelClient.findMany({});

      if (records.length > 0) {
        console.log(`✅ Found ${records.length} records in '${modelKey}'.`);

        // Use console.dir for structured, deep logging of objects
        console.dir(records, { depth: 3 });
      } else {
        console.log(`--- No records found in '${modelKey}' ---`);
      }
    } catch (e) {
      // This catches errors if a model requires complex filtering or has relation issues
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
