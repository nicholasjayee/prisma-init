# 🚀 Prisma Dynamic CSV Ingestion Project

<img src="./image.png" width="100%"/>

A comprehensive guide to setting up a Node.js environment using Yarn, TypeScript, and Prisma. This project is optimized for **dynamic schema generation**, allowing you to instantly turn any CSV file into a database table and API.

---

## 1. Project Initialization

Initialize the project and install the core dependencies.

```bash
# Initialize Yarn
yarn init -y

# Install Development Dependencies
yarn add -D typescript ts-node dotenv @types/node prisma

# Install Runtime Dependencies
yarn add @prisma/client csv-parser

# Initialize TypeScript
npx tsc --init --rootDir src --outDir dist --esModuleInterop --resolveJsonModule --lib es2022 --module nodenext
```

## 2. Prisma Setup

Initialize Prisma.

```bash
# Initialize Prisma (example uses PostgreSQL)
yarn prisma init --datasource-provider postgresql
```

### 2.1. Create the Base Schema (`prisma/schema.base`)

Because this workflow generates models dynamically, we need a "clean slate" template to restore the configuration when resetting the project.

**Create a file named `prisma/schema.base`:**

```prisma
// prisma/schema.base

generator client {
  provider = "prisma-client-js"
}

datasource db {
  provider = "postgresql" // Change to "sqlite" or "mysql" if needed
  url      = env("DATABASE_URL")
}

// NO MODELS HERE - They will be generated automatically by the scripts
```

---

## 3. Scripts Configuration (`package.json`)

Replace your `scripts` section in `package.json` with the following. These scripts handle argument passing via `bash -c` and ensure smooth clean-up operations.

```json
{
  "type": "module",
  "scripts": {
    "dev": "ts-node src/index.ts",

    "prisma:generate": "prisma generate",
    "prisma:migrate": "prisma migrate dev",
    "prisma:studio": "prisma studio",
    "prisma:reset": "prisma migrate reset",
    "prisma:reset:noseed": "prisma migrate reset --skip-seed",

    "prisma:csv:schema": "python prisma/generate_schema.py",
    "prisma:csv:seedgen": "python prisma/generate_seed_ts.py",
    "prisma:seed": "prisma db seed",

    "data:process": "bash -c 'yarn prisma:csv:schema \"$0\" && yarn prisma:csv:seedgen \"$0\"'",
    "data:seed": "bash -c 'yarn prisma:csv:seedgen \"$0\" && yarn prisma:seed'",
    "data:clean": "cp prisma/schema.base prisma/schema.prisma && rm -rf prisma/migrations && prisma db push --force-reset"
  },
  "prisma": {
    "seed": "ts-node --esm prisma/seed.ts"
  }
}
```

---

# ⚙️ Data Ingestion Workflows

This project uses a dynamic workflow. You do not write the Prisma schema manually; instead, you provide a CSV file, and the system generates the database structure and seed data for you.

## 1. 🚀 First Run: Ingesting a New Dataset

Follow this workflow when starting the project or adding a completely new CSV file for the first time.

### Step 1: Generate Schema & Seed Files

Run the process command pointing to your CSV. This script analyzes the CSV headers/types, updates `prisma/schema.prisma`, and creates `prisma/seed.ts`.

```bash
yarn data:process data/StudentsPerformance.csv
```

### Step 2: Create Database Tables

Now that the schema file has models, create the tables in your database.

```bash
yarn prisma:migrate --name init
```

### Step 3: Seed the Database

Inject the data using the seed file generated in Step 1.

```bash
yarn prisma:seed
```

### Step 4: Run the App

Start the server to fetch and display your data.

```bash
yarn dev
```

---

## 2. 🔄 Switching Datasets (The "Clean Slate")

Use this workflow if you want to **replace** the current dataset with a completely different CSV file (e.g., switching from `Students.csv` to `Products.csv`).

### Step 1: Wipe Everything

Because the new CSV has different columns, we must remove the old schema and drop the existing database tables.

```bash
yarn data:clean
```

_(This restores the empty `schema.base` and force-resets the database)_.

### Step 2: Process the New File

Run the standard ingestion workflow with your new file:

```bash
# Process new file
yarn data:process data/NewFile.csv

# Create new tables
yarn prisma:migrate --name new_dataset

# Insert data
yarn prisma:seed

# Run app
yarn dev
```

---

## 3. 📝 Updating Data (Same Structure)

Use this workflow if the **columns** in your CSV haven't changed, but you have updated the rows (data) inside the file and want to reload it.

### Step 1: Reset Data Only

Clear the existing data from the database without deleting the tables.

```bash
yarn prisma:reset:noseed
```

### Step 2: Regenerate Seed & Insert

Re-read the CSV (to catch the new rows) and seed the database immediately.

```bash
yarn data:seed data/StudentsPerformance.csv
```

---

## 4. Application Logic (`src/index.ts`)

When iterating over dynamic models in `src/index.ts`, use the following logic to avoid crashing on internal Prisma properties:

```typescript
import { PrismaClient } from "@prisma/client";
const prisma = new PrismaClient();

async function main() {
  // Filter out internal keys ('$' and '_')
  const modelKeys = Object.keys(prisma).filter(
    (key) => !key.startsWith("$") && !key.startsWith("_")
  );

  for (const modelKey of modelKeys) {
    const modelClient = (prisma as any)[modelKey];

    // SAFETY CHECK: Ensure findMany exists before calling it
    if (!modelClient || typeof modelClient.findMany !== "function") {
      continue;
    }

    console.log(`Fetching data for: ${modelKey}`);
    const records = await modelClient.findMany({});
    console.dir(records, { depth: 3 });
  }
}
```
