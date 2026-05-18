#include <string.h>
#include "esp_rom_gpio.h"
#include "soc/gpio_reg.h"
#include "soc/io_mux_reg.h"
#include "esp_log.h"
#include "esp_err.h"

#include "partition_data.h"

// 링커 최적화 방지 더미 함수 정의
void bootloader_hooks_include(void) {}

// ESP-IDF 부트로더용 저수준 플래시 API 함수 프로토타입 명시적 선언
esp_err_t bootloader_flash_read(size_t src_addr, void *dest, size_t size, bool allow_decrypt);
esp_err_t bootloader_flash_write(size_t dest_addr, void *src, size_t size, bool write_encrypted);
esp_err_t bootloader_flash_erase_sector(size_t sector_no);


// ESP32-S3 부팅 직후 극초반 타이밍 (플래시 드라이버 미기동 상태)
void bootloader_before_init(void) {
    // 하드웨어 초기 설정 전이므로 빈 상태 유지
}

// 부트로더 초기화 완료 후 (플래시 MMU/캐시 및 드라이버 기동 완료 상태)
void bootloader_after_init(void) {
    // 1. GPIO 4번 초기화 및 풀업 설정 (ESP32-S3 저수준 레지스터 제어)
    esp_rom_gpio_pad_select_gpio(4);

    // Input Enable 활성화 및 Pull-Up 활성화
    REG_SET_BIT(IO_MUX_GPIO4_REG, FUN_IE);
    REG_SET_BIT(IO_MUX_GPIO4_REG, FUN_PU);
    REG_CLR_BIT(IO_MUX_GPIO4_REG, FUN_PD);

    esp_rom_delay_us(5000); // GPIO 전위 안정화 대기

    // 2. GPIO 4번 핀의 입력 상태 판독 (LOW(0) = Master / HIGH(1) = Repeater)
    uint32_t gpio_level = (REG_READ(GPIO_IN_REG) >> 4) & 0x1;

    // 3. 타겟 파티션 테이블 선택
    const uint8_t* target_pt = (gpio_level == 0) ? pt_master_bin : pt_repeater_bin;

    // 4. 플래시 메모리 0x8000(파티션 테이블 주소) 데이터 판독
    uint8_t current_pt[3072] __attribute__((aligned(4)));
    bootloader_flash_read(0x8000, current_pt, 3072, false);

    // 5. 현재 플래시 상의 파티션 구조가 타겟 구조와 다른 경우에만 동적으로 덮어쓰기
    if (memcmp(current_pt, target_pt, 3072) != 0) {
        // 0x8000 번지 = 8번 섹터 (0x8000 / 4096 = 8)
        bootloader_flash_erase_sector(8);

        // 플래시 암호화가 활성화되지 않았으므로 write_encrypted=false 로 안정적인 write 보장
        bootloader_flash_write(0x8000, (void*)target_pt, 3072, false);
    }
}
