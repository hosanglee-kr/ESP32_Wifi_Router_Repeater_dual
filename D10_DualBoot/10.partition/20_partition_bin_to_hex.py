def bin_to_c_array(filename, array_name):
    try:
        with open(filename, "rb") as f:
            data = f.read()
    except FileNotFoundError:
        print(f"// Error: {filename} not found!")
        return

    # 3072바이트(패딩 포함 표준 파티션 크기) 맞추기 및 초과 방지 슬라이싱
    if len(data) < 3072:
        data = data + b'\xFF' * (3072 - len(data))
    else:
        data = data[:3072]

    # 16바이트(1행) 단위로 정렬하여 가독성 및 문법 정합성 100% 보장
    rows = []
    for i in range(0, len(data), 16):
        chunk = data[i:i+16]
        hex_row = ", ".join([f"0x{b:02X}" for b in chunk])
        rows.append(f"    {hex_row}")

    formatted = ",\n".join(rows)
    print(f"const uint8_t {array_name}[3072] __attribute__((aligned(4))) = {{\n{formatted}\n}};\n")

# 파일 변환 호출 (pt_master_bin / pt_repeater_bin 명칭 일치화)
bin_to_c_array("pt_master.bin", "pt_master_bin")
bin_to_c_array("pt_repeater.bin", "pt_repeater_bin")
