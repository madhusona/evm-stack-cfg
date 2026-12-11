#!/bin/bash
# compile_single.sh
# Compile ONE .sol file to runtime bytecode.
# If the file has multiple contracts, shows all of them and lets you pick.
#
# Usage:
#   bash compile_single.sh /path/to/sourcecode/3.sol ./bytecode_runtime
#
# Example:
#   bash compile_single.sh ./sourcecode/3.sol ./bytecode_runtime
#   
#   Found 3 contracts in 3.sol:
#     [1] SafeMath          (hex length: 0)
#     [2] ContractReceiver  (hex length: 340)
#     [3] NIZIGEN           (hex length: 8920)
#   
#   Which contract to save? [3]: 3
#   [OK] Saved NIZIGEN runtime bytecode to ./bytecode_runtime/3.txt

SOL_FILE="${1:?Usage: bash compile_single.sh <file.sol> <output_dir>}"
OUT_DIR="${2:?Usage: bash compile_single.sh <file.sol> <output_dir>}"

if [ ! -f "$SOL_FILE" ]; then
    echo "[ERROR] File not found: $SOL_FILE"
    exit 1
fi

mkdir -p "$OUT_DIR"

stem=$(basename "$SOL_FILE" .sol)

# Compile
output=$(solc --bin-runtime "$SOL_FILE" 2>&1)
exit_code=$?

if [ $exit_code -ne 0 ]; then
    echo "[ERROR] solc failed on $SOL_FILE:"
    echo "$output"
    exit 1
fi

# Parse all contract names and their hex
# solc output looks like:
#   ======= filename.sol:ContractName =======
#   Binary of the runtime part:
#   <hex or empty>

# Collect into arrays
names=()
hexes=()

while IFS= read -r line; do
    if echo "$line" | grep -q "^======="; then
        cname=$(echo "$line" | sed 's/.*://;s/ =.*//g')
        names+=("$cname")
    fi
    if echo "$line" | grep -qE '^[0-9a-fA-F]+$'; then
        hexes+=("$line")
    fi
done <<< "$output"

# Also handle contracts with empty runtime (libraries etc)
# Re-parse more carefully
names=()
hexes=()
current_name=""
expect_hex=0

while IFS= read -r line; do
    if echo "$line" | grep -q "^======="; then
        current_name=$(echo "$line" | sed 's/.*://;s/ =.*//g')
    elif echo "$line" | grep -q "Binary of the runtime"; then
        expect_hex=1
    elif [ $expect_hex -eq 1 ]; then
        names+=("$current_name")
        hex_line=$(echo "$line" | tr -d '[:space:]')
        hexes+=("$hex_line")
        expect_hex=0
    fi
done <<< "$output"

n=${#names[@]}

if [ "$n" -eq 0 ]; then
    echo "[ERROR] No contracts found in solc output for $SOL_FILE"
    exit 1
fi

if [ "$n" -eq 1 ]; then
    hex="${hexes[0]}"
    if [ ${#hex} -lt 10 ]; then
        echo "[ERROR] Runtime bytecode for ${names[0]} is too short (${#hex} chars)"
        exit 1
    fi
    echo "$hex" > "$OUT_DIR/${stem}.txt"
    echo "[OK] Saved ${names[0]} runtime bytecode to $OUT_DIR/${stem}.txt (${#hex} hex chars)"
    exit 0
fi

# Multiple contracts - show menu
echo ""
echo "Found $n contracts in $(basename $SOL_FILE):"
echo ""
for i in $(seq 0 $((n - 1))); do
    idx=$((i + 1))
    hlen=${#hexes[$i]}
    printf "  [%d] %-30s (hex length: %d)\n" "$idx" "${names[$i]}" "$hlen"
done

# Default to the last contract (usually the main one)
default=$n
echo ""
read -p "Which contract to save? [$default]: " choice
choice=${choice:-$default}

# Validate
idx=$((choice - 1))
if [ $idx -lt 0 ] || [ $idx -ge $n ]; then
    echo "[ERROR] Invalid choice: $choice"
    exit 1
fi

hex="${hexes[$idx]}"
cname="${names[$idx]}"

if [ ${#hex} -lt 10 ]; then
    echo "[ERROR] Runtime bytecode for $cname is too short (${#hex} chars)"
    echo "        This might be a library or interface with no deployable code."
    exit 1
fi

echo "$hex" > "$OUT_DIR/${stem}.txt"
echo "[OK] Saved $cname runtime bytecode to $OUT_DIR/${stem}.txt (${#hex} hex chars)"