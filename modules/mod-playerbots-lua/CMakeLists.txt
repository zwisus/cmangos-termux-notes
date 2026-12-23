# mod-playerbots-lua: standalone Eluna bridge for the CMaNGOS PlayerBots module.
# It is a drop-in module under <core>/modules/mod-playerbots-lua and also needs
# the guarded registration hook in src/game/LuaEngine/LuaEngine.cpp
# (patches/eluna-cmangos/mod-playerbots-lua/0001-eluna-register-playerbots-table.patch).

option(BUILD_MOD_PLAYERBOTS_LUA "Build the mod-playerbots-lua Eluna bridge" ON)

if(NOT BUILD_MOD_PLAYERBOTS_LUA)
    message(STATUS "Module mod-playerbots-lua: disabled")
    return()
endif()

if(NOT TARGET game)
    message(FATAL_ERROR "mod-playerbots-lua requires the 'game' target")
endif()
if(NOT BUILD_PLAYERBOTS OR NOT TARGET playerbots)
    message(STATUS "Module mod-playerbots-lua: skipped (requires -DBUILD_PLAYERBOTS=ON)")
    return()
endif()
if(NOT BUILD_ELUNA)
    message(STATUS "Module mod-playerbots-lua: skipped (requires -DBUILD_ELUNA=ON)")
    return()
endif()

set(MOD_PLAYERBOTS_LUA_ROOT "${CMAKE_CURRENT_SOURCE_DIR}")

target_sources(game PRIVATE
    "${MOD_PLAYERBOTS_LUA_ROOT}/src/mod-playerbots-lua.cpp"
)
target_include_directories(game PRIVATE
    "${MOD_PLAYERBOTS_LUA_ROOT}/include"
    "${CMAKE_SOURCE_DIR}/src/modules/PlayerBots"
)
target_compile_definitions(game PRIVATE CMANGOS_MOD_PLAYERBOTS_LUA)
target_link_libraries(game PUBLIC playerbots)

# Manager item Lua. The C++ API table (PlayerBots) is registered in every Eluna
# state by the guarded hook; this file only uses that public Lua API.
install(DIRECTORY "${MOD_PLAYERBOTS_LUA_ROOT}/lua/"
    DESTINATION "${BIN_DIR}/lua_scripts"
    FILES_MATCHING PATTERN "*.lua"
)

message(STATUS "Module mod-playerbots-lua: enabled")
