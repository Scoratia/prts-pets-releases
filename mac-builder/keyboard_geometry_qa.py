from PySide6.QtCore import QRect,QPoint
from prts_pets.core.state import Mode
from prts_pets.ui.keyboard_caps import Keycap,body_geometry
p=first;size=p.settings.height;original=p.skin.id;rows=0
for skin in ('wisadel/default','wisadel/leading_role'):
 p.command('skin',skin);settle(160);assert p.skin.id==skin
 for mode in (Mode.IDLE,Mode.SIT,Mode.SLEEP):
  p.command('mode',mode);settle(160)
  for height in (100,260):
   p.change_setting('height',height);settle(90)
   for mirrored in (False,True):
    p.pet.mirror=mirrored
    geometry=body_geometry(p);assert geometry is not None
    x,y,h=geometry;assert h>0
    cap=Keycap('A',x,y,h,False);cap.age=.29;cap.update();settle(20)
    screen=app.screenAt(QPoint(round(x),round(y))) or app.primaryScreen()
    assert screen.availableGeometry().contains(cap.geometry())
    assert cap.cap<=64 and cap.cap>=18
    cap.close();cap.deleteLater();rows+=1
p.command('skin',original);p.command('mode',Mode.IDLE);p.change_setting('height',size)
p.pet.mirror=False;settle(120)
(user_dir/'keyboard-geometry.json').write_text(json.dumps({'actual_skin_pose_size_mirror_cases':rows,'single_screen_available_bounds':True,'physical_multi_monitor_dpi_tested':False}))
print('Actual sprite keycap geometry:',rows,'skin/pose/size/mirror cases',flush=True)
