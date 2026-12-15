class_name FuelTank
extends RefCounted
## The ship's Jump Fuel / Propellant (GDD §4, the first of the 4 core
## currencies), in kg. Thrusters burn it here; descents, jumps and fast
## travel (later in M2 and M3) draw from the same tank.
##
## Owner: the server, through the FlightBody that holds it (replicated in
## M7); clients never draw or add.

signal changed(amount: float)

## Below this many kg the tank counts as empty (float rounding).
const EMPTY_EPSILON := 1e-6

## Tank size, in kg.
var capacity := 0.0
## Propellant aboard, in kg.
var amount := 0.0


func _init(tank_capacity := 0.0, start_amount := 0.0) -> void:
	capacity = maxf(tank_capacity, 0.0)
	amount = clampf(start_amount, 0.0, capacity)


## Share of the tank that is full, 0..1.
func fraction() -> float:
	return amount / capacity if capacity > 0.0 else 0.0


## True when no propellant is left.
func is_empty() -> bool:
	return amount <= 0.0


## Takes up to `wanted` kg and returns how much it got. Never goes below 0.
func draw(wanted: float) -> float:
	if wanted <= 0.0 or amount <= 0.0:
		return 0.0
	var got := minf(wanted, amount)
	amount -= got
	if amount < EMPTY_EPSILON:
		amount = 0.0
	changed.emit(amount)
	return got


## Adds up to the free space and returns how much went in.
func add(kg: float) -> float:
	var put := clampf(kg, 0.0, capacity - amount)
	amount += put
	if put > 0.0:
		changed.emit(amount)
	return put
