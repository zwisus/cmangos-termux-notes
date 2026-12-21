# mod-combat-spread: C++ outgoing-packet bridge + Lua rules for combat spread.
# Drop this directory into <core>/modules/ after applying the shared module
# autoload patch and the mod's guarded WorldSession hook patch.

option(BUILD_MOD_COMBAT_SPREAD "Build the mod-combat-spread module" ON)

if(NOT BUILD_MOD_COMBAT_SPREAD)
    message(STATUS "Module mod-combat-spread: disabled")
    return()
endif()

if(NOT TARGET game)
    message(FATAL_ERROR "mod-combat-spread requires the 'game' target")
endif()
if(NOT BUILD_ELUNA)
    message(FATAL_ERROR "mod-combat-spread requires -DBUILD_ELUNA=ON")
endif()

set(MOD_COMBAT_SPREAD_ROOT "${CMAKE_CURRENT_SOURCE_DIR}")

target_sources(game PRIVATE
    "${MOD_COMBAT_SPREAD_ROOT}/src/mod-combat-spread.cpp"
)
target_include_directories(game PRIVATE
    "${MOD_COMBAT_SPREAD_ROOT}/include"
)
target_compile_definitions(game PRIVATE CMANGOS_MOD_COMBAT_SPREAD)

# The module owns both Lua rules; cmake --install puts them beside Eluna's
# masterscript/extensions. They are not copied into upstream contrib/.
install(DIRECTORY "${MOD_COMBAT_SPREAD_ROOT}/lua/"
    DESTINATION "${BIN_DIR}/lua_scripts"
)

message(STATUS "Module mod-combat-spread: enabled")
