import sys,glob; from PIL import Image,ImageDraw
fs=sorted(glob.glob(sys.argv[1]+'/*.png')); c=int(sys.argv[3]); ims=[Image.open(f).convert('RGB') for f in fs]; w=int(sys.argv[4]); h=w*9//16
S=Image.new('RGB',(c*w,-(-len(ims)//c)*h))
for i,(m,f) in enumerate(zip(ims,fs)): m=m.resize((w,h)); ImageDraw.Draw(m).text((5,5),f[-8:-4],fill='yellow'); S.paste(m,(i%c*w,i//c*h))
S.save(sys.argv[2])
