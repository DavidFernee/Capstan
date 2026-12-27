"""The stretches of railway that can be cut, each small enough to be fetched while a train stands at a platform. Which one: LEG in the environment, or Hawthorn's.
A leg ends at the station where the next begins. box: the country cut, metres from its own nought (at), never more than 8192 a side. ways: the platforms' tracks, in order."""
import os

MAPS_CITY, MAPS_NORTH = (144.940, -37.850, 145.045, -37.795), (144.950, -37.835, 145.125, -37.585)
def north(title, at, box, *stops, **more): return dict(title=title, at=at, box=box, maps=MAPS_NORTH, stops=stops, auto=True, **more)
# Each stop: its name, where the middle of the platform is that trains from the city use (degrees), and how far from there the map's may be.
LEGS = dict(
    hawthorn=dict(title='Hawthorn', at=(-37.8205, 144.985), box=(-2300, -1300, 4300, 1900), maps=MAPS_CITY, auto=False),
    clifton=north('Clifton Hill', (-37.8055, 144.981), (-2100, -2500, 1800, 2400), ('Flinders Street', -37.81819, 144.96587, 'FSS Platform 1'), ('Jolimont', -37.81644, 144.98384), ('West Richmond', -37.81473, 144.99146), ('North Richmond', -37.81043, 144.99245), ('Collingwood', -37.80438, 144.99371), ('Victoria Park', -37.79915, 144.99437), ('Clifton Hill', -37.78883, 144.9953), city=True),
    preston=north('Preston', (-37.7640, 144.996), (-1900, -3700, 1900, 3800), ('Clifton Hill', -37.78883, 144.9953), ('Rushall', -37.7833, 144.99244), ('Merri', -37.77771, 144.99295), ('Northcote', -37.76979, 144.99524), ('Croxton', -37.76418, 144.99696), ('Thornbury', -37.75501, 144.99853), ('Bell', -37.74651, 145.00007), ('Preston', -37.7389, 145.00048)),
    keon=north('Keon Park', (-37.7175, 145.006), (-1900, -3300, 1900, 3400), ('Preston', -37.7389, 145.00048), ('Regent', -37.72849, 145.00269), ('Reservoir', -37.71687, 145.00692), ('Ruthven', -37.70831, 145.00938), ('Keon Park', -37.69584, 145.01166)),
    epping=north('Epping', (-37.6740, 145.021), (-2100, -3500, 2300, 3500), ('Keon Park', -37.69584, 145.01166), ('Thomastown', -37.68031, 145.01424), ('Lalor', -37.66543, 145.01737), ('Epping', -37.65213, 145.03232)),
    mernda=north('Mernda', (-37.6270, 145.066), (-4300, -4000, 3900, 4000), ('Epping', -37.65213, 145.03232), ('South Morang', -37.64914, 145.06682), ('Middle Gorge', -37.64406, 145.09206), ('Hawkstowe', -37.62318, 145.09737), ('Mernda', -37.60238, 145.10093)),
)
NAME = os.environ.get('LEG', 'hawthorn'); LEG = LEGS[NAME]
