import bpy, importlib, sys
m=[k for k in sys.modules if k.endswith('mpfb')]; print('MODS',m)
from importlib import import_module
L=import_module(m[0]+'.services.locationservice').LocationService
print('DATA',L.get_user_data(), L.get_mpfb_data()); print([x for x in dir(bpy.ops.mpfb)][:200])
