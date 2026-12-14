class_name QaErrorLog
extends Logger
## Collects every engine error, script error and push_error / push_warning
## while a QA scenario runs, so a run fails on "SCRIPT ERROR" even when the
## game keeps going. Godot can call a logger from any thread, so the list is
## guarded by a mutex. See docs/QA.md §4.

var errors: Array[String] = []
var warnings: Array[String] = []
var _mutex := Mutex.new()


func start() -> void:
	OS.add_logger(self)


func stop() -> void:
	OS.remove_logger(self)


func _log_error(
	function: String,
	file: String,
	line: int,
	code: String,
	rationale: String,
	_editor_notify: bool,
	error_type: int,
	_script_backtraces: Array[ScriptBacktrace]
) -> void:
	var text := "%s:%d %s(): %s" % [file, line, function, rationale if rationale != "" else code]
	_mutex.lock()
	if error_type == ERROR_TYPE_WARNING:
		warnings.append(text)
	else:
		errors.append(text)
	_mutex.unlock()


func take_errors() -> Array[String]:
	_mutex.lock()
	var out := errors.duplicate()
	_mutex.unlock()
	return out
