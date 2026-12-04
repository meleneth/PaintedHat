from PIL import Image
import numpy as np
from scipy.ndimage import binary_fill_holes, label, gaussian_filter
from pathlib import Path
p=Path(__file__).parent
im=Image.open(p/'original.webp').convert('RGB').resize((1248,1248),Image.Resampling.LANCZOS)
a=np.asarray(im).astype(float); r,g,b=a.transpose(2,0,1); y,x=np.indices(r.shape)
# Restrict to the painted silhouette, excluding the purple tape at the edges.
from PIL import ImageDraw
roi=Image.new('L',im.size); ImageDraw.Draw(roi).polygon([(70,850),(85,720),(150,640),(300,625),(365,690),(375,560),(415,500),(400,360),(430,240),(500,130),(620,65),(770,65),(865,145),(960,270),(995,420),(915,450),(800,320),(730,255),(655,250),(625,320),(740,455),(790,650),(800,710),(950,640),(1080,665),(1140,770),(1145,885),(1070,990),(1010,1070),(815,1145),(480,1155),(230,1070),(100,980)],fill=255)
roi=np.asarray(roi)>0
score=(b-r)-0.48*np.maximum(g-r,0)
raw=(score>17)&(b>40)&roi
lab,n=label(raw); counts=np.bincount(lab.ravel()); counts[0]=0; main=lab==counts.argmax()
# Retain nearby flecks and dark paint cavities, without swallowing the backdrop.
from scipy.ndimage import binary_dilation
near=binary_dilation(main,iterations=12); mask=(raw&near)|main
filled=binary_fill_holes(mask); holes=filled&~mask; hl,hn=label(holes); hc=np.bincount(hl.ravel()); small=(hc<1800); small[0]=False; mask|=small[hl]
alpha=np.clip((score-9)/19,0,1)*mask
alpha=np.maximum(alpha, gaussian_filter(mask.astype(float),.65)*.60*mask)
alpha=np.where(mask&~raw,1,alpha)
alpha=gaussian_filter(alpha,.45)
# Separate artwork into overlapping anatomical sections. Front brim covers crown seam.
seam=760+0.00022*(x-610)**2
parts={'brim':y>=seam-32,'crown':(y<=seam+38)&(y>=385),'curl':(y<=430)&(x<835),'tip':(y<=450)&(x>=795)}
# Use the same global UV space, preserving registration.
for name,m in {'full':np.ones_like(mask),**parts}.items():
    rgba=np.dstack([a.astype('uint8'),np.rint(alpha*m*255).astype('uint8')]); Image.fromarray(rgba).save(p/'textures'/f'{name}.png')
