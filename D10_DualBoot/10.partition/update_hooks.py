# =========================================================================================
#  ESP32-S3 Dual-App Partition Compiler & Bootloader Auto-Patcher
# =========================================================================================
#  [설명]
#   1. 본 스크립트는 `pt_master.csv` 및 `pt_repeater.csv` 파티션 정의 파일을 자동으로 읽어
#      ESP-IDF의 `gen_esp32part.py` 도구를 통해 각각의 `.bin` 바이너리 파일로 자동 컴파일합니다.
#   2. 생성된 바이너리를 3072바이트 크기(0xFF 패딩)로 정확히 정렬하여 16바이트 규격 C 배열로 변환합니다.
#   3. 변환된 깨끗한 데이터를 `bootloader_hooks.c` 파일 내부의 헥사 어레이 영역에 자동 주입합니다.
#
#  [사용법]
#   - CSV 파일들의 파티션 오프셋/크기를 변경하신 후, 터미널에서 다음 명령어를 실행하십시오:
#     $ python update_hooks.py
#   - 실행이 완료되면 별도의 수동 복사-붙여넣기 없이 `bootloader_hooks.c` 파일이 완전 패치됩니다.
#   - 이후 `pio run` 명령을 실행해 최종 배포용 부트로더 및 메인 펌웨어를 빌드하시면 됩니다.
# =========================================================================================

import os
import re
import sys
import subprocess

def compile_csv_to_bin():
    # 1. 윈도우 사용자 홈 디렉토리 기반 gen_esp32part.py 경로 동적 확보 (하드코딩 방지)
    user_home = os.path.expanduser("~")
    gen_tool_path = os.path.join(user_home, ".platformio", "packages", "framework-espidf", "components", "partition_table", "gen_esp32part.py")
    
    if not os.path.exists(gen_tool_path):
        print(f"// Error: ESP-IDF gen_esp32part.py tool not found at: {gen_tool_path}")
        print("// Please check your PlatformIO packages path.")
        sys.exit(1)

    print(f"Using ESP-IDF partition tool at: {gen_tool_path}")

    # 2. 파티션 CSV 컴파일 리스트 정의
    partitions = [
        ("pt_master.csv", "pt_master.bin"),
        ("pt_repeater.csv", "pt_repeater.bin")
    ]

    # 3. subprocess로 자동 컴파일 구동
    for csv_file, bin_file in partitions:
        if not os.path.exists(csv_file):
            print(f"// Error: CSV file not found: {csv_file}")
            sys.exit(1)
        
        print(f"Compiling {csv_file} -> {bin_file}...")
        try:
            # sys.executable로 가상환경 python.exe를 안전하게 자동 추적하여 호출
            subprocess.run([sys.executable, gen_tool_path, csv_file, bin_file], check=True)
            print(f"Successfully compiled: {bin_file}")
        except subprocess.CalledProcessError as e:
            print(f"// Error compiling partition table: {e}")
            sys.exit(1)

def get_c_array_content(filename):
    with open(filename, "rb") as f:
        data = f.read()
    # 3072 bytes padding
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

# 메인 실행 흐름
if __name__ == "__main__":
    # Phase 1: CSV -> BIN 컴파일 자동 수행
    compile_csv_to_bin()
    print("-" * 80)

    # Phase 2: BIN -> C Array 생성 및 hooks 자동 패치
    hooks_path = "../../bootloader_components/custom_hooks/bootloader_hooks.c"
    master_bin = "pt_master.bin"
    repeater_bin = "pt_repeater.bin"

    if not os.path.exists(hooks_path):
        hooks_path = "e:/241224_Sub/50_2540/Platformio7/ESP32_Wifi_Router_Repeater_dual/bootloader_components/custom_hooks/bootloader_hooks.c"

    print(f"Reading binaries and patching C source at: {hooks_path}")

    master_content = get_c_array_content(master_bin)
    repeater_content = get_c_array_content(repeater_bin)

    with open(hooks_path, "r", encoding="utf-8") as f:
        code = f.read()

    # Regular expressions to locate and overwrite the array contents cleanly
    pattern_master = r"(const uint8_t pt_master_bin\[3072\] __attribute__\(\(aligned\(4\)\)\) = \{)[^}]+(\};)"
    pattern_repeater = r"(const uint8_t pt_repeater_bin\[3072\] __attribute__\(\(aligned\(4\)\)\) = \{)[^}]+(\};)"

    # Format replacements properly
    code = re.sub(pattern_master, rf"\g<1>\n{master_content}\n\g<2>", code)
    code = re.sub(pattern_repeater, rf"\g<1>\n{repeater_content}\n\g<2>", code)

    with open(hooks_path, "w", encoding="utf-8") as f:
        f.write(code)

    print("SUCCESS: CSV compiled to BIN, and bootloader_hooks.c updated with aligned hex partitions!")
