#-----------------------------------------------------------------------------
set(MODULE_NAME Server)

#-----------------------------------------------------------------------------
file(GLOB_RECURSE FLASK_SERVER_FILES "${CMAKE_CURRENT_SOURCE_DIR}/flask_server/*")

foreach(file ${FLASK_SERVER_FILES})
	file(RELATIVE_PATH rel_file "${CMAKE_CURRENT_SOURCE_DIR}" "${file}")
	list(APPEND RELATIVE_FLASK_SERVER_FILES "${rel_file}")
endforeach()

set(MODULE_PYTHON_SCRIPTS
  ${MODULE_NAME}.py
  env_init.py
    config.py
    server_setup_thread.py
#	${RELATIVE_FLASK_SERVER_FILES}
  )
message("saassasasa${RELATIVE_FLASK_SERVER_FILES}")
file(GLOB WHEELS_FILES "${CMAKE_CURRENT_SOURCE_DIR}/Resources/wheels/*")
foreach(file ${WHEELS_FILES})
    file(RELATIVE_PATH rel_file "${CMAKE_CURRENT_SOURCE_DIR}" "${file}")
    list(APPEND RELATIVE_WHEELS_FILES "${rel_file}")
endforeach()


set(MODULE_PYTHON_RESOURCES
  Resources/Icons/${MODULE_NAME}.png
  Resources/UI/${MODULE_NAME}.ui
    Resources/Config/requirements.txt
    Resources/Config/config.yml
    ${RELATIVE_WHEELS_FILES}
  )
#-----------------------------------------------------------------------------
slicerMacroBuildScriptedModule(
  NAME ${MODULE_NAME}
  SCRIPTS ${MODULE_PYTHON_SCRIPTS}
  RESOURCES ${MODULE_PYTHON_RESOURCES}
  WITH_GENERIC_TESTS
  )

#-----------------------------------------------------------------------------
if(BUILD_TESTING)

  # Register the unittest subclass in the main script as a ctest.
  # Note that the test will also be available at runtime.
  slicer_add_python_unittest(SCRIPT ${MODULE_NAME}.py)

  # Additional build-time testing
  add_subdirectory(Testing)
endif()
