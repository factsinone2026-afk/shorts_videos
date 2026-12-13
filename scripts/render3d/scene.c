// Ray-marched emblem for Champion's Move: ivory pawn looks into a gold mirror and sees a gold queen.
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
typedef struct{float x,y,z;}v3;
static v3 V(float x,float y,float z){v3 r={x,y,z};return r;}
static v3 add(v3 a,v3 b){return V(a.x+b.x,a.y+b.y,a.z+b.z);}
static v3 sub(v3 a,v3 b){return V(a.x-b.x,a.y-b.y,a.z-b.z);}
static v3 mul(v3 a,float s){return V(a.x*s,a.y*s,a.z*s);}
static v3 mulv(v3 a,v3 b){return V(a.x*b.x,a.y*b.y,a.z*b.z);}
static float dot(v3 a,v3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static float len(v3 a){return sqrtf(dot(a,a));}
static v3 nrm(v3 a){return mul(a,1.f/len(a));}
static v3 cross(v3 a,v3 b){return V(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);}
static float clampf(float x,float a,float b){return x<a?a:x>b?b:x;}
static float mixf(float a,float b,float t){return a+(b-a)*t;}
static float smin(float a,float b,float k){float h=clampf(0.5f+0.5f*(b-a)/k,0,1);return mixf(b,a,h)-k*h*(1-h);}
// rounded cylinder: radius r, half height h, rounding e (centered at y)
static float rcyl(v3 p,float y,float r,float h,float e){float dx=sqrtf(p.x*p.x+p.z*p.z)-r+e,dy=fabsf(p.y-y)-h+e;
  float ox=fmaxf(dx,0),oy=fmaxf(dy,0);return fminf(fmaxf(dx,dy),0)+sqrtf(ox*ox+oy*oy)-e;}
// capped cone from y0 (r0) to y1 (r1)
static float ccone(v3 p,float y0,float r0,float y1,float r1){float q=sqrtf(p.x*p.x+p.z*p.z);float py=p.y-(y0+y1)/2,h=(y1-y0)/2;
  float k2x=r1-r0,k2y=2*h;float cax=q-fminf(q,(py<0)?r0:r1),cay=fabsf(py)-h;
  float t=clampf(((r1-q)*k2x+(h-py)*k2y)/(k2x*k2x+k2y*k2y),0,1);float cbx=q-r1+k2x*t,cby=py-h+k2y*t;
  float s=(cbx<0&&cay<0)?-1:1;return s*sqrtf(fminf(cax*cax+cay*cay,cbx*cbx+cby*cby));}
static float sph(v3 p,float x,float y,float z,float r){return len(sub(p,V(x,y,z)))-r;}
static float torus(v3 p,float y,float R,float r){float q=sqrtf(p.x*p.x+p.z*p.z)-R;float dy=p.y-y;return sqrtf(q*q+dy*dy)-r;}
static float pawn(v3 p){
  float d=rcyl(p,0.07f,0.56f,0.07f,0.03f);
  d=smin(d,rcyl(p,0.19f,0.47f,0.06f,0.04f),0.04f);
  d=smin(d,torus(p,0.27f,0.36f,0.05f),0.05f);
  d=smin(d,ccone(p,0.28f,0.34f,1.00f,0.15f),0.08f);
  d=smin(d,rcyl(p,1.03f,0.30f,0.04f,0.035f),0.05f);
  d=smin(d,sph(p,0,1.33f,0,0.29f),0.06f);
  return d;}
static float queen(v3 p){
  float d=rcyl(p,0.08f,0.62f,0.08f,0.03f);
  d=smin(d,rcyl(p,0.22f,0.52f,0.06f,0.04f),0.04f);
  d=smin(d,torus(p,0.31f,0.40f,0.05f),0.05f);
  d=smin(d,ccone(p,0.32f,0.40f,1.40f,0.15f),0.08f);
  d=smin(d,torus(p,1.42f,0.27f,0.05f),0.05f);
  d=smin(d,torus(p,1.52f,0.22f,0.04f),0.04f);
  d=smin(d,ccone(p,1.52f,0.18f,1.92f,0.42f),0.06f);
  float dome=sph(p,0,1.84f,0,0.30f); d=smin(d,dome,0.05f);
  for(int i=0;i<9;i++){float a=i*6.2831853f/9; d=fminf(d,sph(p,0.43f*cosf(a),1.98f,0.43f*sinf(a),0.075f));}
  d=fminf(d,sph(p,0,2.20f,0,0.09f));
  return d;}
// mirror frame
static v3 MC,MU,MV,MN; static float MA=0.62f,MB=0.92f;
static v3 PAWNP; static v3 QP; static float QS=1.0f;
static float frame(v3 p){v3 q=sub(p,MC);float u=dot(q,MU),v=dot(q,MV),w=dot(q,MN);
  float e=sqrtf((u/MA)*(u/MA)+(v/MB)*(v/MB));float d2=(e-1)*fminf(MA,MB)/ fmaxf(1e-3f,sqrtf(1.f))*0.92f;
  float f=sqrtf(d2*d2*1.0f+w*w)-0.07f;
  // stand
  v3 sp=sub(p,V(MC.x,0,MC.z));
  float stem=rcyl(sp,(MC.y-MB)/2,0.05f,(MC.y-MB)/2,0.02f);
  float base=rcyl(sp,0.04f,0.36f,0.04f,0.03f);
  return fminf(f,smin(stem,base,0.06f));}
// world: 0 = normal, 1 = mirror world
static float map(v3 p,int world,int *id){
  float best=1e9f;*id=0;
  float fl=p.y; if(fl<best){best=fl;*id=3;}
  if(world==0){float d=pawn(sub(p,PAWNP));if(d<best){best=d;*id=1;}
    d=frame(p);if(d<best){best=d;*id=2;}}
  else {float d=queen(mul(sub(p,QP),1.f/QS))*QS;if(d<best){best=d;*id=4;}}
  return best;}
static v3 normal(v3 p,int w){int id;float e=0.0008f;
  return nrm(V(map(add(p,V(e,0,0)),w,&id)-map(sub(p,V(e,0,0)),w,&id),map(add(p,V(0,e,0)),w,&id)-map(sub(p,V(0,e,0)),w,&id),map(add(p,V(0,0,e)),w,&id)-map(sub(p,V(0,0,e)),w,&id)));}
static float march(v3 ro,v3 rd,int w,float tmax,int *id){float t=0.002f;for(int i=0;i<220;i++){v3 p=add(ro,mul(rd,t));float d=map(p,w,id);if(d<0.0004f*t+0.0002f)return t;t+=d*0.8f;if(t>tmax)break;}*id=-1;return 1e9f;}
static float shadow(v3 ro,v3 rd,int w){float res=1,t=0.02f;int id;for(int i=0;i<64;i++){float h=map(add(ro,mul(rd,t)),w,&id);if(id==3&&h==ro.y+rd.y*t){} if(h<0.001f)return 0;res=fminf(res,10*h/t);t+=clampf(h,0.01f,0.25f);if(t>6)break;}return clampf(res,0,1);}
static float ao(v3 p,v3 n,int w){float o=0,s=1;int id;for(int i=1;i<=5;i++){float h=0.03f*i;o+=(h-map(add(p,mul(n,h)),w,&id))*s;s*=0.7f;}return clampf(1-2.5f*o,0,1);}
static v3 bgcol(v3 rd,int w){float g=clampf(rd.y*0.5f+0.5f,0,1);
  if(w==1) return V(0.03f+0.05f*g,0.035f+0.05f*g,0.06f+0.08f*g);
  return V(0.008f+0.012f*g,0.007f+0.010f*g,0.006f+0.008f*g);}
static v3 shade(v3 ro,v3 rd,int w,int depth);
static v3 L1,L2,L3;
static v3 surf(v3 p,v3 rd,v3 n,int id,int w,int depth){
  v3 base;float spec=0,rough=0,metal=0;
  if(id==1){base=V(0.93f,0.90f,0.84f);spec=0.5f;rough=40;}
  else if(id==2||id==4){base=V(1.0f,0.74f,0.30f);metal=1;spec=1;rough=60;}
  else { // floor
    float cs=0.7f;int cx=(int)floorf(p.x/cs),cz=(int)floorf(p.z/cs);
    base=((cx+cz)&1)?V(0.47f,0.58f,0.34f):V(0.92f,0.92f,0.82f);
    if(w==1) base=mul(base,0.6f);
    float fade=expf(-((p.x+0.1f)*(p.x+0.1f)*0.22f+(p.z-0.0f)*(p.z-0.0f)*0.45f)); base=mul(base,0.55f*fade+0.004f); spec=0.35f*fade;rough=80;}
  float a=ao(p,n,w); v3 col=V(0,0,0);
  v3 Ls[3]={L1,L2,L3}; v3 Lc[3]={V(1.0f,0.95f,0.85f),V(1.0f,0.75f,0.35f),V(0.45f,0.55f,0.9f)}; float Li[3]={2.3f,1.3f,0.6f};
  for(int k=0;k<3;k++){v3 l=Ls[k];float dif=fmaxf(dot(n,l),0);float sh=(k==0&&dif>0)?shadow(add(p,mul(n,0.003f)),l,w):1;
    v3 h=nrm(sub(l,rd));float sp=powf(fmaxf(dot(n,h),0),rough)*spec;
    v3 dc=metal?V(0,0,0):base; v3 sc=metal?base:V(1,1,1);
    col=add(col,mul(mulv(Lc[k],add(mul(dc,dif*0.9f),mul(sc,sp*(metal?1.6f:0.7f)))),Li[k]*sh));}
  col=add(col,mul(base,0.06f*a));
  if((metal||id==3||id==1)&&depth<2){v3 r=sub(rd,mul(n,2*dot(rd,n)));float fr=metal?1.0f:(id==3?0.25f:0.08f)+0.5f*powf(1-fmaxf(dot(n,mul(rd,-1)),0),5);
    v3 rc=shade(add(p,mul(n,0.004f)),r,w,depth+1); col=add(col,mul(mulv(rc,metal?base:V(1,1,1)),fr*(metal?0.85f:1)*a));}
  return mul(col,a*0.6f+0.4f);}
static v3 shade(v3 ro,v3 rd,int w,int depth){
  int id;float t=march(ro,rd,w,30,&id);
  // glass plane (only world 0)
  if(w==0){float dn=dot(rd,MN);if(fabsf(dn)>1e-4f){float tg=dot(sub(MC,ro),MN)/dn;if(tg>0.002f&&tg<t){v3 p=add(ro,mul(rd,tg));v3 q=sub(p,MC);float u=dot(q,MU),v=dot(q,MV);
        if((u/MA)*(u/MA)+(v/MB)*(v/MB)<1){ // into mirror world: continue through glass with a slight tint
          v3 c=shade(p,rd,1,depth); float fres=0.06f+0.3f*powf(1-fabsf(dn),4);
          v3 rr=sub(rd,mul(MN,2*dn)); v3 rc=depth<1?shade(add(p,mul(rr,0.01f)),rr,0,depth+1):V(0,0,0);
          float streak=clampf(1-fabsf((u*0.8f+v*0.6f)+0.25f)*4,0,1)*0.10f+clampf(1-fabsf((u*0.8f+v*0.6f)-0.18f)*9,0,1)*0.06f;
          return add(add(mul(c,0.92f),mul(rc,fres)),V(streak,streak,streak*1.05f));}}}}
  if(id<0) return bgcol(rd,w);
  v3 p=add(ro,mul(rd,t)); v3 n=(id==3)?V(0,1,0):normal(p,w);
  v3 c=surf(p,rd,n,id,w,depth);
  float fog=expf(-0.02f*t*t*0.2f); return add(mul(c,fog),mul(bgcol(rd,w),1-fog));}
int main(int argc,char**argv){
  int W=atoi(argv[1]),H=atoi(argv[2]);float camx=argc>3?atof(argv[3]):0;float tx=argc>4?atof(argv[4]):0;float fov=argc>5?atof(argv[5]):1.6f; float ty=argc>6?atof(argv[6]):1.05f;
  PAWNP=V(-0.95f,0,-0.35f); MC=V(0.62f,1.55f,0.35f);
  MN=nrm(V(-0.45f,0,-1.0f)); MV=V(0,1,0); MU=nrm(cross(MV,MN));
  L1=nrm(V(-0.6f,1.0f,-0.7f)); L2=nrm(V(1.0f,0.6f,0.9f)); L3=nrm(V(-1.0f,0.3f,0.8f));
  v3 ro=V(camx,1.75f,-5.6f);
  {v3 dir=nrm(sub(V(MC.x,MC.y-0.1f,MC.z),ro)); QP=add(MC,mul(dir,2.4f)); QP.y=0;}
 v3 ta=V(tx,ty,0); v3 f=nrm(sub(ta,ro)),r=nrm(cross(V(0,1,0),f)),u=cross(f,r);
  unsigned char *img=malloc(W*H*3);
  #pragma omp parallel for schedule(dynamic,4)
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){v3 acc=V(0,0,0);
    for(int sy=0;sy<2;sy++)for(int sx=0;sx<2;sx++){float px=(2*(x+0.25f+0.5f*sx)-W)/H,py=-(2*(y+0.25f+0.5f*sy)-H)/H;
      v3 rd=nrm(add(add(mul(r,px),mul(u,py)),mul(f,fov)));acc=add(acc,shade(ro,rd,0,0));}
    acc=mul(acc,0.25f);
    for(int k=0;k<3;k++){float c=k==0?acc.x:k==1?acc.y:acc.z;c=c/(1+c*0.55f);c=powf(clampf(c,0,1),1/2.2f);img[(y*W+x)*3+k]=(unsigned char)(c*255+0.5f);}}
  printf("P6 %d %d 255\n",W,H);fwrite(img,1,W*H*3,stdout);return 0;}
