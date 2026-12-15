#include "../keychron/keymap.c"

bool rgb_matrix_indicators_advanced_user(uint8_t led_min, uint8_t led_max) {
    uint8_t hue = rgb_matrix_get_hue();
    uint16_t free_percent = (uint16_t)hue * 100 / 85;
    if (free_percent > 100) {
        free_percent = 100;
    }
    uint8_t used_percent = 100 - free_percent;
    const int32_t band = 2000;
    for (uint8_t i = led_min; i < led_max; i++) {
        if (used_percent == 0) {
            rgb_matrix_set_color(i, 0, 255, 0);
            continue;
        }
        if (used_percent == 100) {
            rgb_matrix_set_color(i, 255, 0, 0);
            continue;
        }
        int32_t delta = (int32_t)g_led_config.point[i].x * 100 - (int32_t)used_percent * 225;
        if (delta <= -band) {
            rgb_matrix_set_color(i, 255, 0, 0);
        } else if (delta >= band) {
            rgb_matrix_set_color(i, 0, 255, 0);
        } else {
            uint8_t blend = (uint8_t)(((delta + band) * 255) / (2 * band));
            rgb_matrix_set_color(i, 255 - blend, blend, 0);
        }
    }
    return false;
}
