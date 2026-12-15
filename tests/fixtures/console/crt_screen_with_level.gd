extends CrtScreen
## Test screen with one open sub-level that Back closes first.

var open_levels := 1


func back() -> bool:
	if open_levels == 0:
		return false
	open_levels -= 1
	return true
