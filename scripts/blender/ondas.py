"""Mapa de ondulação da água, sem emendas. Uso: uv run --with numpy --with pillow python scripts/blender/ondas.py"""
import os
import numpy as np
from PIL import Image
n=512; r=np.random.default_rng(5); k=np.fft.fftfreq(n)*n; X,Y=np.meshgrid(k,k); K=np.hypot(X,Y); A=np.where((K>3)&(K<90),np.maximum(K, 1)**-1.55*np.exp(-((K-9)/60)**2)*(1+.9*np.cos(2*np.arctan2(Y,X))),0)
h=np.fft.ifft2(np.fft.fft2(r.normal(size=(n,n)))*A).real; h/=h.std(); gx=(np.roll(h,-1,1)-np.roll(h,1,1)); gy=(np.roll(h,-1,0)-np.roll(h,1,0)); s=max(gx.std(),gy.std())*3.2
im=np.stack([gx/s*.5+.5,gy/s*.5+.5,h/6+.5],-1); Image.fromarray((np.clip(im,0,1)*255).astype('u1')).save(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../public/texturas3d/ondas.webp'),quality=90)
