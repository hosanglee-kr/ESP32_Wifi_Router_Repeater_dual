idf_component_register(SRCS "bootloader_hooks.c"
                       INCLUDE_DIRS ".")

target_link_options(${COMPONENT_LIB} INTERFACE "-Wl,--undefined=bootloader_hooks_include")
