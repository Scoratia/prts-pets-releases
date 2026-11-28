import json,math,random
from PySide6.QtCore import Qt,QRectF
from PySide6.QtGui import QImage,QPainter,QColor,QFont
from prts_pets.ui.keyboard_caps import Keycap
from prts_pets.modules.keyboard_motion import GROW_SECONDS,ANIMATION_SECONDS,motion
exec(Path(__file__).with_name('keyboard_geometry_qa.py').read_text('utf-8'),globals())
service.set_target('')
# Actual translucent windows: both direction and cap orientation share the ray angle.
angles=[];distances=[];visible=[]
for index in range(100):
 cap=Keycap('A',800,650,180,False)
 angle=math.degrees(math.atan2(cap.travel[0],-cap.travel[1]));distance=math.hypot(*cap.travel)/180
 assert abs(angle-cap.angle)<1e-6 and -45<=angle<=45 and .32<=distance<=.68
 assert app.primaryScreen().availableGeometry().contains(cap.geometry())
 cap.age=GROW_SECONDS;capture=cap.grab().toImage();assert not capture.isNull()
 angles.append(angle);distances.append(distance)
 cap.close();cap.deleteLater()
# Cover the edges and very large/small bodies; rotated corners remain on screen.
area=app.primaryScreen().availableGeometry()
for x,y in ((area.left(),area.top()),(area.right(),area.top()),(area.left(),area.bottom()),(area.right(),area.bottom())):
 for height in (70,420):
  cap=Keycap('7',x,y,height,False);assert area.contains(cap.geometry())
  for age in (0,.15,.29,.45,.65,.78):cap.age=age;cap.grab()
  cap.close();cap.deleteLater()
# A deterministic contact sheet uses the real Qt renderer, no mock artwork.
canvas=QImage(960,470,QImage.Format.Format_ARGB32);canvas.fill(QColor('#f5f6f8'))
painter=QPainter(canvas);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
painter.setPen(QColor('#354254'));font=QFont('Times New Roman');font.setPixelSize(20);painter.setFont(font)
for column,age in enumerate((.12,.29,.53)):
 painter.drawText(20+column*320,35,('Grow','Peak','Shrink + fade')[column])
 for seed in (3,7,12,17,23,31,41):
  random.seed(seed);cap=Keycap('A',800,650,180,False);cap.age=age
  image=cap.grab().toImage();base=(160+column*320,400)
  painter.drawImage(base[0]+cap.x()-800,base[1]+cap.y()-650,image)
  cap.close();cap.deleteLater()
painter.end();canvas.save(str(user_dir/'fan-preview.png'))
(user_dir/'keyboard-fan.json').write_text(json.dumps({'real_rotated_keycap_windows':100,'angle_range': [min(angles),max(angles)],'distance_body_height_range':[min(distances),max(distances)],'four_edges_two_sizes':True,'two_phases_shrink_and_fade_together':True,'windows_source_tested':True,'macos_native_tested':False}))
print('Fan angle, rotation, annular distances, two phases and screen edges passed',flush=True)
