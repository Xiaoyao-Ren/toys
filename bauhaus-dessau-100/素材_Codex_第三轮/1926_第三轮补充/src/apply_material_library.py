from pathlib import Path
import bpy,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from blender_materials import apply
apply()
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if '--save' in args:bpy.ops.wm.save_as_mainfile(filepath=str(Path(args[args.index('--save')+1]).resolve()))
