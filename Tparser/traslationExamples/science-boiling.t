
/*
Original:
The temperature at which water boils depends on pressure. At standard atmospheric pressure water boils at 100 degrees Celsius. When pressure is reduced, water can boil at room temperature. This happens because the vapor pressure of the liquid equals the surrounding pressure at a lower temperature.
*/

// Language T (correct variant):
communicator ScienceAuthority;
communicator Reader;

_reader := Reader;
_writer := ScienceAuthority;


class PhysicalQuantity : entity;
class Temperature : PhysicalQuantity
[
    int degrees_celsius;
];

class Pressure : PhysicalQuantity;

class Liquid : entity
[
    Pressure vapor_pressure;
];

class Environment : entity
[
    Pressure surrounding_pressure;
];

class Boiling : event
[
    Liquid substance;
    Temperature boiling_temperature;
    Pressure ambient_pressure;
];

info {standard_atmospheric, reduced} (Pressure);
info {depends_on} (Temperature, Pressure);
info {lower} (Temperature, Temperature);
info {at_temperature} (event, Temperature);
info {at_pressure} (event, Pressure);

proc boil(Liquid liq);
proc reduce(Pressure p);

Liquid water;
Environment surroundings;

Pressure standard_pressure;
standard_atmospheric(standard_pressure);

Temperature temp_100_celsius;
temp_100_celsius.{ degrees_celsius = 100; };

Temperature room_temperature;
Temperature lower_temperature;
lower(lower_temperature, temp_100_celsius);

// The temperature at which water boils depends on pressure.
Boiling water_boiling;
water_boiling.{ substance = water; };
depends_on(water_boiling.boiling_temperature, surroundings.surrounding_pressure);

// At standard atmospheric pressure water boils at 100 degrees Celsius.
event standard_boil := boil(water);
standard_boil @ at_pressure(standard_pressure);
standard_boil @ at_temperature(temp_100_celsius);

// When pressure is reduced, water can boil at room temperature.
event pressure_drop := reduce(surroundings.surrounding_pressure);
reduced(surroundings.surrounding_pressure);

event room_boil := boil(water);
room_boil @ possible;
room_boil @ at_temperature(room_temperature);
room_boil @ at_pressure(surroundings.surrounding_pressure);
pressure_drop() => room_boil();

// This happens because the vapor pressure of the liquid equals the surrounding pressure at a lower temperature.
proc vapor_equilibrium(Liquid liq, Environment env)
{
    if (equals(liq.vapor_pressure, env.surrounding_pressure))
    {
        boil(liq) @ possible @ at_temperature(lower_temperature);
    };
};

event equilibrium := vapor_equilibrium(water, surroundings);
equilibrium() => room_boil();

/*
Back-translation:
The temperature at which water boils depends on the surrounding pressure.
At standard atmospheric pressure, water boils at a temperature of 100 degrees Celsius.
When the surrounding pressure is reduced, water can boil at room temperature.
This happens because the vapor pressure of the liquid equals the surrounding pressure, which occurs at a lower temperature.
*/

// Case 6: assignment syntax
// Single field — dot form is normal
Temperature temp_one;
temp_one.degrees_celsius = 100;

// Several fields — block form
Temperature temp_many;
temp_many.{ degrees_celsius = 100; };
