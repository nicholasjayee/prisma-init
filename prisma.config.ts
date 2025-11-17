// prisma.config.ts
import "dotenv/config"; // <--- Add this line first to load .env variables
import { defineConfig, env } from "prisma/config";

export default defineConfig({
  schema: "prisma/schema.prisma",
  migrations: {
    path: "prisma/migrations",
  },
  engine: "classic",
  datasource: {
    // This will now successfully read DATABASE_URL from process.env
    url: env("DATABASE_URL"),
  },
});
