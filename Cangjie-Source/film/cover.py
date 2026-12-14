"""Render the 16:9 campaign key art from the exact same geometry as the film."""
from visual import *
from PIL import Image
import visual as stage
stage.background(1,3.5)
ribbon(3.7,920,522,.44);orbit(1382,526,391,1,.9)
cube(1382,512,144,2.7,'FFRR',.31,-.63,.46,-.126,.095,10)
brandmark(148,149,1.02)
txt('CANGJIE   /   1.0.6',201,164,38,accent,'m')
txt('方寸之间',110,499,202,ink,'s')
txt('用仓颉解开魔方的循环之谜',127,651,61,ink,'b')
line(133,764,258,764,accent,.92,5)
txt('从变量、函数到并发计算',131,869,43,sub,'r')
Image.frombytes('RGB',(1920,1080),rgb,'raw','BGRX').save(base/'build/cover.jpg',quality=97,subsampling=0)
