
cd D10_DualBoot/30.uploadFirware
# 1. 칩 전체 초기화 (기존 잔여 NVS 데이터 등 충돌 방지)
python C:\Users\A0122016023\.platformio\packages\tool-esptoolpy\esptool.py --chip esp32s3 erase_flash

# 2. 커스텀 부트로더 업로드 (S3는 0x0 번지)
python C:\Users\A0122016023\.platformio\packages\tool-esptoolpy\esptool.py --chip esp32s3 write_flash --flash_size 4MB 0x0 bootloader.bin

# 3. 마스터 펌웨어 및 리피터 펌웨어를 지정된 절대 주소에 직접 업로드
# (파티션 테이블은 부트로더가 부팅 시 자동 생성하므로 따로 업로드 생략 가능하거나 초기 A버전 업로드)
python C:\Users\A0122016023\.platformio\packages\tool-esptoolpy\esptool.py --chip esp32s3 write_flash --flash_size 4MB 0x20000 esp32_wifi_repeater.bin
python C:\Users\A0122016023\.platformio\packages\tool-esptoolpy\esptool.py --chip esp32s3 write_flash --flash_size 4MB 0x200000 esp32_wifi_nat_router.bin

