import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(here, "../..");

const candidates = [
  process.env.FLAGSLEUTH_PYTHON,
  resolve(root, ".venv", "Scripts", "python.exe"),
  resolve(root, ".venv", "bin", "python")
].filter(Boolean);

const python = candidates.find((candidate) => existsSync(candidate)) ?? "python";

const child = spawn(python, ["scripts/e2e_backend.py"], {
  cwd: root,
  stdio: "inherit",
  env: process.env
});

for (const signal of ["SIGINT", "SIGTERM"]) {
  process.on(signal, () => child.kill(signal));
}

child.on("exit", (code) => process.exit(code ?? 0));
