#include "../keychron/keymap.c"

bool rgb_matrix_indicators_advanced_user(uint8_t led_min, uint8_t led_max) {
    if (rgb_matrix_get_mode() != RGB_MATRIX_SOLID_COLOR) {
        return false;
    }
    uint8_t hue = rgb_matrix_get_hue();
    uint16_t free_percent = (uint16_t)hue * 100 / 85;
    if (free_percent > 100) {
        free_percent = 100;
    }
    uint8_t used_percent = 100 - free_percent;
    static bool ranks_ready = false;
    static uint8_t ranks[RGB_MATRIX_LED_COUNT];
    if (!ranks_ready) {
        for (uint16_t i = 0; i < RGB_MATRIX_LED_COUNT; i++) {
            uint16_t rank = 0;
            for (uint16_t j = 0; j < RGB_MATRIX_LED_COUNT; j++) {
                if (g_led_config.point[j].x < g_led_config.point[i].x ||
                    (g_led_config.point[j].x == g_led_config.point[i].x &&
                     (g_led_config.point[j].y < g_led_config.point[i].y ||
                      (g_led_config.point[j].y == g_led_config.point[i].y && j < i)))) {
                    rank++;
                }
            }
            ranks[i] = (uint8_t)rank;
        }
        ranks_ready = true;
    }
    uint16_t red_count = ((uint16_t)used_percent * RGB_MATRIX_LED_COUNT + 50) / 100;
    for (uint8_t i = led_min; i < led_max; i++) {
        if (ranks[i] < red_count) {
            rgb_matrix_set_color(i, 255, 0, 0);
        } else {
            rgb_matrix_set_color(i, 0, 255, 0);
        }
    }
    return false;
}
