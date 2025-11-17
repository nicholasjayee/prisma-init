import csv
import re
import os
import sys
from typing import List, Optional

# --- Type Inference Helpers ---

def infer_prisma_type(value: str) -> str:
    """Infers the best possible Prisma scalar type based on a single sample value."""
    if not value or not isinstance(value, str):
        return "String"

    value = value.strip()

    # 1. Check for Boolean
    if value.lower() in ('true', 'false', '0', '1', 'yes', 'no'):
        return "Boolean"

    # 2. Check for DateTime (relaxed regex)
    # Allows YYYY-MM-DD or YYYY-MM-DD [T or space] HH:MM:SS (optional milliseconds/Z)
    if re.match(r'^\d{4}-\d{2}-\d{2}([\sT]\d{2}:\d{2}:\d{2}(\.\d+)?Z?)?$', value):
        return "DateTime"

    # 3. Check for Float
    if re.match(r'^-?\d+\.\d+$', value):
        return "Float"

    # 4. Check for Int
    if re.match(r'^-?\d+$', value):
        return "Int"
        
    return "String"


def get_most_permissive_type(sample_values: List[str]) -> str:
    """Analyzes a list of samples and returns the least restrictive type needed."""
    
    # Hierarchy: DateTime > Float > Int > Boolean > String
    current_best = "Boolean"

    for value in sample_values:
        inferred = infer_prisma_type(value)
        
        if inferred == "String":
            return "String"
        
        if inferred == "DateTime":
            return "DateTime"

        if inferred == "Float":
            if current_best not in ("DateTime", "Float"):
                current_best = "Float"
        
        if inferred == "Int":
            if current_best not in ("DateTime", "Float", "Int"):
                current_best = "Int"
        
    return current_best if current_best != "Boolean" else "String"
    
# --- Main Generator Logic ---

def generate_prisma_model(csv_file_path: str) -> tuple[Optional[str], Optional[str]]:
    """Reads a CSV file, infers types, and generates the Prisma model string."""
    try:
        with open(csv_file_path, mode='r', newline='', encoding='utf-8') as file:
            reader = csv.reader(file)
            try:
                header = next(reader)
            except StopIteration:
                print(f"Error: CSV file '{csv_file_path}' is empty.")
                return None, None
            
            # Sample the first 10 rows for robust type inference
            samples = [row for i, row in zip(range(10), reader)]
            
    except FileNotFoundError:
        print(f"Error: CSV file not found at {csv_file_path}")
        return None, None
    except Exception as e:
        print(f"Error reading CSV file '{csv_file_path}': {e}")
        return None, None

    # --- 1. Model Naming Convention (PascalCase) ---
    base_name = os.path.basename(csv_file_path).replace('.csv', '')
    model_name = "".join(word.capitalize() for word in re.split(r'[-_ ]', base_name) if word)
    
    if not model_name:
        print(f"Error: Could not determine a valid model name from {csv_file_path}")
        return None, None

    fields = []
    id_field_found = False
    
    # --- 2. Iterate and Define Fields ---
    
    for i, column_name in enumerate(header):
        
        # FIX 1: Clean column name for illegal characters (like /) before camelCase conversion
        # Replace non-alphanumeric/non-whitespace characters with an underscore
        cleaned_column_name = re.sub(r'[^a-zA-Z0-9\s_]', '_', column_name)
        
        # Split on spaces and underscores, filtering out empty strings
        field_name_parts = [part for part in re.split(r'[_\s]+', cleaned_column_name) if part]

        if not field_name_parts:
            # Skip if the column header was effectively empty or only contained illegal chars
            continue

        # Convert to camelCase (Safest structure matching seed.ts logic)
        field_name = field_name_parts[0].lower()
        
        # Capitalize subsequent parts
        for part in field_name_parts[1:]:
            if part: # Defensive check for empty part
                field_name += part.capitalize()
        
        # Ensure we have enough data in the sample rows for this column
        sample_values = [
            row[i] for row in samples 
            if len(row) > i and row[i] is not None and row[i].strip() != ''
        ]

        inferred_type = get_most_permissive_type(sample_values)
        
        # --- 3. ID Handling ---
        
        is_potential_id_name = column_name.lower() in ('id', f'{model_name.lower()}id') or 'id' in field_name.lower()
        
        # Check uniqueness across samples for potential IDs
        # We only consider it unique if the number of non-empty samples equals the number of unique values
        is_unique_in_samples = len(sample_values) > 0 and (len(sample_values) == len(set(sample_values)))
        
        # FIX 2: Only designate a column as @id if it seems unique and we haven't found one yet.
        is_primary_key = is_potential_id_name and is_unique_in_samples and not id_field_found
        
        if is_primary_key:
            id_field_found = True
            
            id_default = ""
            if inferred_type == "Int":
                id_default = "@default(autoincrement())"
            
            field_definition = f"  {field_name} {inferred_type} @id {id_default}"
            
        else:
            # Determine nullability based on sample completeness
            # If every sample value for this column was non-empty, assume it's required.
            is_required = len(sample_values) == len(samples) 
            optional_marker = "" if is_required else "?"
            
            field_definition = f"  {field_name} {inferred_type}{optional_marker}"
            
            # Special handling for unique identifiers (always required if unique)
            if 'email' in column_name.lower() or 'key' in column_name.lower() or 'slug' in column_name.lower() or 'unique' in column_name.lower():
                 field_definition = field_definition.replace('?', '') + " @unique"
                 
        
        # Add @map if the original column header needed cleaning or conversion
        if field_name != column_name:
             # Use the original column name in the @map directive
             field_definition += f" @map(\"{column_name}\")"

        fields.append(field_definition)

    # --- 4. Add Default ID if no reliable ID was found ---
    if not id_field_found:
        fields.insert(0, f"  id Int @id @default(autoincrement())")
        print(f"Note: No reliable unique ID found for {model_name}. Added default `id` field.")


    model_string = [
        f"\n// Generated from {os.path.basename(csv_file_path)}",
        f"model {model_name} {{",
        *fields,
        "}"
    ]
    return "\n".join(model_string), model_name


def update_schema_prisma(model_string: Optional[str], model_name: Optional[str], schema_path: str = "prisma/schema.prisma"):
    """Injects the new model block into schema.prisma, avoiding duplicates."""
    if not model_string or not model_name:
        return

    try:
        # Ensure the prisma directory exists
        os.makedirs(os.path.dirname(schema_path), exist_ok=True)
        
        if os.path.exists(schema_path):
            with open(schema_path, 'r') as f:
                content = f.read()
            
            if f"model {model_name} {{" in content:
                print(f"⚠️ Skipping: Model '{model_name}' already exists in schema.prisma. No changes made.")
                return
            
            with open(schema_path, 'a') as f:
                f.write(model_string)
            
        else:
            # Provide a minimal default schema structure
            initial_schema = f"""
datasource db {{
  provider = "sqlite"
  url      = env("DATABASE_URL")
}}

generator client {{
  provider = "prisma-client-js"
}}
"""
            with open(schema_path, 'w') as f:
                f.write(initial_schema.strip())
                f.write(model_string)
            
        print(f"✅ Successfully added model '{model_name}' to {schema_path}.")

    except Exception as e:
        print(f"Error updating schema.prisma ({schema_path}): {e}")

# --- Execution ---
if __name__ == "__main__":
    SCHEMA_PATH = "prisma/schema.prisma"
    
    # Check for command-line arguments
    if len(sys.argv) < 2:
        print("Error: No CSV file path provided.")
        print("Usage: python generate_schema.py <path/to/file1.csv> [<path/to/file2.csv> ...]")
        sys.exit(1)

    csv_files_to_process = sys.argv[1:]
    
    # Ensure prisma output directory is ready
    os.makedirs(os.path.dirname(SCHEMA_PATH), exist_ok=True)

    # Generate and inject models for all specified CSV files
    for f_path in csv_files_to_process:
        model_block, model_name = generate_prisma_model(f_path)
        update_schema_prisma(model_block, model_name, SCHEMA_PATH)