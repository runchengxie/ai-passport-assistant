# Vendor test applicability

The unmodified pinned FoloToy single-board distribution runs 81 host tests but fails with 17 failures and 18 errors. Its inherited multi-board tests reference board source/config/assets removed by that distribution. Those preexisting inapplicable tests are explicitly skipped, retaining their bodies for reference. No runtime code was changed to satisfy them. New Passport-specific tests cover variant selection and target rejection.

Inapplicable test methods:

- `test_alientek_directory_keeps_atk_board_types`
- `test_board_display_name_comes_from_kconfig_prompt`
- `test_board_menu_has_explicit_target_defaults`
- `test_board_menu_is_sorted_and_matches_cmake`
- `test_board_target_matching_uses_complete_kconfig_symbols`
- `test_bread_compact_esp32_config_supports_sh1106`
- `test_bread_compact_nt26_supports_sh1106`
- `test_build_does_not_create_zip_by_default`
- `test_build_options_json_is_forwarded`
- `test_camera_board_defaults_are_declared_by_board_config`
- `test_current_matrix_uniqueness_and_p4_variants`
- `test_esp_hi_emoji_pack_matches_runtime_assets`
- `test_esp_vocat_default_style_overrides_emote_board_defaults`
- `test_explicit_board_config_rejects_different_board_directory`
- `test_explicit_board_config_rejects_incompatible_target`
- `test_inferred_board_config_rejects_incompatible_target`
- `test_language_and_wake_word_are_forwarded`
- `test_lcd_board_exposes_curated_display_options`
- `test_m5stack_directory_can_omit_manufacturer_prefix`
- `test_m5stack_tab5_supports_st7121_and_st7123_panels`
- `test_new_manufacturer_directories_keep_existing_board_types`
- `test_nothrow_camera_constructor_exposes_mirror_options`
- `test_official_directory_can_keep_legacy_board_type`
- `test_optional_usb_camera_options_require_camera_to_be_enabled`
- `test_same_leaf_names_are_scoped_by_manufacturer`
- `test_variant_name_disambiguates_shared_board_directory`
- `test_zip_flag_is_forwarded`
