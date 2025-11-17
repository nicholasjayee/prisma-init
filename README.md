This documentation has been thoroughly reviewed, clarified, and updated to reflect the robust two-stage schema generation and seeding pipeline (Python preparation + TypeScript execution).

---

# 🚀 Initializing Yarn, TypeScript, and Prisma Project

A step-by-step guide to setting up a modern Node.js project environment using Yarn, TypeScript, and the Prisma ORM, optimized for external CSV data ingestion.

## 1. Project and Core Setup

Initialize the project and install necessary dependencies, preparing the environment for TypeScript and Prisma.

```bash
# Initialize a new Yarn project
yarn init -y

# Install core dependencies (TypeScript, TS runner, dotenv, Prisma)
yarn add -D typescript ts-node dotenv @types/node prisma

# Initialize TypeScript configuration file (tsconfig.json)
npx tsc --init --rootDir src --outDir dist --esModuleInterop --resolveJsonModule --lib es2022 --module nodenext
```

## 2. Prisma Initialization

Initialize Prisma and configure the database provider.

```bash
# Initialize Prisma configuration (example uses SQLite)
yarn prisma init --datasource-provider sqlite
```

### 2.1. Environment Configuration

Ensure your `.env` file contains the database connection URL (e.g., `DATABASE_URL="file:./dev.db"` for SQLite).

**_Configuration Adjustments (Review/Manual):_**

| File                   | Change                                               | Notes                  |
| :--------------------- | :--------------------------------------------------- | :--------------------- |
| `prisma/schema.prisma` | Verify `provider` is set correctly (e.g., `sqlite`). | Standard Prisma setup. |

## 3. Define Project Scripts in `package.json`

Set the project type to `module` and define critical scripts for schema generation, database migration, and the custom seeding workflow.

**Required `package.json` Content:**

```json
{
  "name": "your-project-name",
  "version": "1.0.0",
  "type": "module",
  "scripts": {
    "dev": "ts-node src/index.ts",
    "prisma:generate": "prisma generate",
    "prisma:migrate": "prisma migrate dev",

    "prisma:csv:schema": "python prisma/generate_schema.py",
    "prisma:csv:seedgen": "python prisma/generate_seed_ts.py",
    "prisma:seed": "prisma db seed",

    "data:process": "yarn prisma:csv:schema $1 && yarn prisma:csv:seedgen $1",
    "data:seed": "yarn prisma:seed:csv $1 && yarn prisma:seed"
  },
  "prisma": {
    "seed": "ts-node --esm prisma/seed.ts"
  },
  "devDependencies": {
    // ... dependencies
  },
  "dependencies": {
    // ... dependencies
  }
}
```

---

# ⚙️ Data Ingestion Workflow

The workflow relies on two custom Python scripts:

1.  `generate_schema.py`: Infers types and generates the Prisma model definition into `schema.prisma`.
2.  `generate_seed_ts.py`: Reads the full CSV data, performs type/name mapping, and generates a static `prisma/seed.ts` file containing raw insertion payloads.

## 4. Generate Schema and Data Structure

This process reads the CSV file(s), infers types, and creates/updates the Prisma schema file.

### Step 4.1. Run Schema Generation

Pass one or more CSV file paths to the custom schema generation script.

```bash
# Example: Generate schema models for multiple CSV files
yarn prisma:csv:schema data/StudentsPerformance.csv data/Users.csv
```

### Step 4.2. Apply Database Migration

After the schema file is updated, apply the changes to the database.

```bash
# Runs `prisma migrate dev` (which also runs `prisma generate`)
yarn prisma:migrate
```

*(Ensure you run `prisma migrate` after *any* changes to `schema.prisma`)*.

## 5. Generate Static Seed Data and Execute Seeding

This two-step process generates the static seed file (`seed.ts`) and then runs the standard Prisma seed hook to insert the data.

### Step 5.1. Generate the Seed File

The Python script generates the large, static data structure directly into `prisma/seed.ts`. **Note:** You only pass the CSV file path to the generation step.

```bash
# Execute the Python generator to create the seed.ts file
yarn prisma:csv:seedgen data/StudentsPerformance.csv
```

### Step 5.2. Run the Seed Command

Execute the standard `prisma db seed` command, which executes the newly generated `prisma/seed.ts`.

```bash
# Execute the generated TypeScript seed file
yarn prisma:seed
```

---

## 💡 Quick Combined Workflow (Most Reliable)

For a streamlined, one-shot operation that generates the schema, migrates the DB, and seeds the data:

```bash
# 1. Generate Schema and Model
yarn prisma:csv:schema data/StudentsPerformance.csv

# 2. Migrate Database (Applies schema changes)
yarn prisma:migrate

# 3. Generate Static Seed File
yarn prisma:csv:seedgen data/StudentsPerformance.csv

# 4. Execute Seed Insertion
yarn prisma:seed
```
