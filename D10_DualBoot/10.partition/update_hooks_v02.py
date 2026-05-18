import os
import re
import sys
import subprocess

def compile_csv_to_bin():
    user_home = os.path.expanduser("~")
    gen_tool_path = os.path.join(user_home, ".platformio", "packages", "framework-espidf", "components", "partition_table", "gen_esp32part.py")
    
    if not os.path.exists(gen_tool_path):
        print(f"// Error: ESP-IDF gen_esp32part.py tool not found at: {gen_tool_path}")
        sys.exit(1)

    print(f"Using ESP-IDF partition tool at: {gen_tool_path}")

    partitions = [
        ("pt_master.csv", "pt_master.bin"),
        ("pt_repeater.csv", "pt_repeater.bin")
    ]

    for csv_file, bin_file in partitions:
        if not os.path.exists(csv_file):
            print(f"// Error: CSV file not found: {csv_file}")
            sys.exit(1)
        
        print(f"Compiling {csv_file} -> {bin_file}...")
        try:
            subprocess.run([sys.executable, gen_tool_path, csv_file, bin_file], check=True)
            print(f"Successfully compiled: {bin_file}")
        except subprocess.CalledProcessError as e:
            print(f"// Error compiling partition table: {e}")
            sys.exit(1)

def get_c_array_content(filename):
    with open(filename, "rb") as f:
        data = f.read()
    if len(data) < 3072:
        data = data + b'\xFF' * (3072 - len(data))
    else:
        data = data[:3072]
    
    rows = []
    for i in range(0, len(data), 16):
        chunk = data[i:i+16]
        hex_row = ", ".join([f"0x{b:02X}" for b in chunk])
        rows.append(f"    {hex_row}")
    return ",\n".join(rows)

if __name__ == "__main__":
    compile_csv_to_bin()
    print("-" * 80)

    # ★★★ 타겟 경로를 bootloader_hooks.c 에서 partition_data.h 로 변경 ★★★
    target_header_path = "../../bootloader_components/custom_hooks/partition_data.h"
    master_bin = "pt_master.bin"
    repeater_bin = "pt_repeater.bin"

    if not os.path.exists(target_header_path):
        target_header_path = "e:/241224_Sub/50_2540/Platformio7/ESP32_Wifi_Router_Repeater_dual/bootloader_components/custom_hooks/partition_data.h"

    print(f"Reading binaries and patching Header source at: {target_header_path}")

    master_content = get_c_array_content(master_bin)
    repeater_content = get_c_array_content(repeater_bin)

    with open(target_header_path, "r", encoding="utf-8") as f:
        code = f.read()

    pattern_master = r"(const uint8_t pt_master_bin\[3072\] __attribute__\(\(aligned\(4\)\)\) = \{)[^}]+(\};)"
    pattern_repeater = r"(const uint8_t pt_repeater_bin\[3072\] __attribute__\(\(aligned\(4\)\)\) = \{)[^}]+(\};)"

    code = re.sub(pattern_master, rf"\g<1>\n{master_content}\n\g<2>", code)
    code = re.sub(pattern_repeater, rf"\g<1>\n{repeater_content}\n\g<2>", code)

    with open(target_header_path, "w", encoding="utf-8") as f:
        f.write(code)

    print("SUCCESS: CSV compiled to BIN, and partition_data.h updated cleanly!")
