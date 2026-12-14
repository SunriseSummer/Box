// Analytic rounded cubies, enamel insets, studio softboxes and a depth buffer.
// No external meshes, textures or OpenGL context required.
#include <cmath>
#include <cstdint>
#include <algorithm>
#include <vector>
using namespace std;
struct V {
    float x,y,z;
    V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
    V operator*(float k)const{return {x*k,y*k,z*k};}
    float dot(V b)const{return x*b.x+y*b.y+z*b.z;}
    V unit()const{return *this*(1.f/sqrtf(max(1e-16f,dot(*this))));}
};
const V X={1,0,0},Y={0,1,0},Z={0,0,1},W={1,1,1};
const V axes[6]={Z,X,Y,Z*-1,X*-1,Y*-1};
const V us[6]={X,Z*-1,X,X,Z,X},vs[6]={Y,Y,Z*-1,Y*-1,Y,Z};
const V color[6]={{29,202,226},{255,92,55},{199,217,236},{252,183,54},{148,114,253},{51,217,148}};
struct Mat { V a,b,c;
    V operator*(V v)const{return a*v.x+b*v.y+c*v.z;}
    Mat operator*(Mat r)const{return {*this*r.a,*this*r.b,*this*r.c};}
};
Mat rx(float a){float c=cosf(a),s=sinf(a);return {X,{0,c,s},{0,-s,c}};}
Mat ry(float a){float c=cosf(a),s=sinf(a);return {{c,0,-s},Y,{s,0,c}};}
Mat rz(float a){float c=cosf(a),s=sinf(a);return {{c,s,0},{-s,c,0},Z};}
struct P {float x,y,z;V c;};
inline float sat(float x){return min(1.f,max(0.f,x));}
inline float pow4(float a){return a*a*a*a;}
inline float pow8(float a){return pow4(a)*pow4(a);}
struct Render {
    int w,h,ss;
    float cx,cy,focal,dist;
    V camera;
    vector<float> depth;
    vector<uint32_t> rgb;
    float shine;
    inline P point(V p,V n,int id,float ao){
        V eye=(camera-p).unit();
        float view=sat(eye.dot(n));
        V refl=n*(2*view)-eye;
        float fres=pow4(1-view);
        float soft=sat((n.y*.62f-n.x*.36f+n.z*.68f)*.55f+.45f);
        float hot=pow8(sat(-refl.x*.64f+refl.y*.72f+refl.z*.26f));
        float stripe=pow8(sat(1-fabsf(refl.x+.28f*refl.y+.34f)*1.1f))*sat(.5f+refl.y);
        float side=pow8(sat(refl.x*.84f+refl.y*.35f-refl.z*.41f));
        float sheen=pow8(sat(refl.y*.89f-refl.x*.10f-refl.z*.44f));
        float band=pow4(sat(1-fabsf(refl.y-.15f-refl.x*.22f)*2.2f));
        V col;
        if(id>=0){
            float lum=.69f+.25f*soft+.044f*p.y-.022f*p.x+.025f*p.z;
            col=color[id]*(lum*ao)+V{4,10,17};
            col=col+W*(hot*24+23*stripe+40*sheen+band*7)+V{150,195,234}*(fres*.62f+side*.34f);
        }else{
            col=V{7,11,20}+V{13,20,30}*(soft*soft+.13f*p.y)+V{85,118,162}*(.62f*fres+side+.12f*band)+V{200,227,254}*(.70f*hot+.62f*stripe+.91f*sheen);
            col=col*ao;
        }
        // Keep the sweep from clipping green into cyan or violet into white.
        // Only the moving reflection is attenuated, never the enamel base.
        float sweep=.38f*pow4(sat(1-fabsf(p.x-.38f*p.y-shine)*.88f));
        if(id==4 || id==5){
            const float headroom=sat((255.f-max(col.y,col.z))/96.f);
            sweep*=.045f+.955f*headroom;
        }
        col=col+V{206,236,255}*sweep;
        float z=1.f/(dist-p.z);
        return {cx+p.x*focal*z,cy-p.y*focal*z,z,col};
    }
    inline void tri(P a,P b,P c){
        float ux=b.x-a.x,uy=b.y-a.y,vx=c.x-a.x,vy=c.y-a.y;
        float det=ux*vy-uy*vx;
        if(fabsf(det)<.0005f)return;
        int l=max(0,(int)ceilf(min(a.x,min(b.x,c.x)))), r=min(w-1,(int)floorf(max(a.x,max(b.x,c.x))));
        int t=max(0,(int)ceilf(min(a.y,min(b.y,c.y)))), d=min(h-1,(int)floorf(max(a.y,max(b.y,c.y))));
        if(l>r||t>d)return;
        float inv=1.f/det; ux*=inv;uy*=inv;vx*=inv;vy*=inv;
        float dz1=b.z-a.z,dz2=c.z-a.z;
        V dc1=b.c-a.c,dc2=c.c-a.c;
        // Keep the original barycentric coordinate system.
        P lo=a,mid=b,hi=c;
        if(lo.y>mid.y)swap(lo,mid);
        if(mid.y>hi.y)swap(mid,hi);
        if(lo.y>mid.y)swap(lo,mid);
        float da=(hi.x-lo.x)/max(.00001f,hi.y-lo.y);
        float db=(mid.x-lo.x)/max(.00001f,mid.y-lo.y);
        float dc=(hi.x-mid.x)/max(.00001f,hi.y-mid.y);
        for(int y=t;y<=d;y++){
            float k=y-a.y;
            float e=lo.x+(y-lo.y)*da, f=y<mid.y?lo.x+(y-lo.y)*db:hi.x+(y-hi.y)*dc;
            int le=max(l,(int)min(e,f)-1), ri=min(r,(int)max(e,f)+1);
            for(int x=le;x<=ri;x++){
                float u=(x-a.x)*vy-k*vx,v=ux*k-uy*(x-a.x);
                if(u<-.00003f||v<-.00003f||u+v>1.00003f)continue;
                float z=a.z+u*dz1+v*dz2;
                int i=y*w+x;
                if(z<=depth[i])continue;
                depth[i]=z;
                V m=a.c+dc1*u+dc2*v;
                rgb[i]=0xff000000u|(min(255,(int)m.x)<<16)|(min(255,(int)m.y)<<8)|min(255,(int)m.z);
            }
        }
    }
    void side(V p,V u,V v,V n,int id,float ao) {
        if(n.dot(camera-p)<-4.f)return;
        // Parametrise the rounded black chassis as a dilated inner box.
        const float size=.492f, rad=.082f, core=size-rad;
        const float grid[]={-size,-.463f,-.435f,-core,-.14f,.14f,core,.435f,.463f,size};
        P a[2][10];
        for(int i=0;i<10;i++){
            float s=grid[i],sc=clamp(s,-core,core);
            for(int j=0;j<10;j++){
                float t=grid[j],tc=clamp(t,-core,core);
                V normal=(n*rad+u*(s-sc)+v*(t-tc)).unit();
                V q=p+n*core+u*sc+v*tc+normal*rad;
                P &r=a[i%2][j];r=point(q,normal,-1,ao);
                if(i&&j){
                    tri(a[(1-i%2)][j-1],a[i%2][j-1],r);
                    tri(a[(1-i%2)][j-1],a[(1-i%2)][j],r);
                }
            }
        }
        if(id<0||n.dot(camera-p)<-.5f)return;
        // Five nested rings form the raised edge around a slightly crowned face.
        static const float widths[]={.454f,.453f,.449f,.438f,.414f,.294f,.15f};
        static const float heights[]={.490f,.499f,.506f,.511f,.514f,.517f,.518f};
        static const float slopes[]={6.f,1.7f,.72f,.205f,.05f,.023f,.01f};
        constexpr int res=10,N=4*res;
        P loop[2][N];
        P center=point(p+n*.519f,n,id,1.f);
        for(int i=0;i<7;i++){
            const float wide=widths[i],cv=wide*.235f,ct=wide-cv;
            for(int j=0;j<N;j++){
                int k=j/res; float angle=(k+(j%res)/float(res-1))*1.57079633f;
                float ax=cosf(angle),ay=sinf(angle);
                float x=(k==0||k==3?ct:-ct)+cv*ax,y=(k<2?ct:-ct)+cv*ay;
                V off=u*x+v*y;
                V normal=(n+(u*ax+v*ay)*slopes[i]+off*.045f).unit();
                P &a=loop[i%2][j];
                a=point(p+n*heights[i]+off,normal,id,i==0?.66f:i==1?.85f:1.f);
            }
            for(int j=0;j<N;j++){
                int k=(j+1)%N;
                if(i){
                    tri(loop[i%2][j],loop[i%2][k],loop[1-i%2][k]);
                    tri(loop[i%2][j],loop[1-i%2][j],loop[1-i%2][k]);
                }
                if(i==6)tri(center,loop[i%2][j],loop[i%2][k]);
            }
        }
    }
    void draw(uint32_t* out,int stride,int x0,int y0,int ww,int hh,int samples,float* pars,uint8_t* state){
        ss=samples;w=ww*ss;h=hh*ss;
        float x=pars[0],y=pars[1],scale=pars[2],yaw=pars[3],pitch=pars[4],roll=pars[5],gap=pars[6],spin=pars[7],theta=pars[8];
        shine=pars[9];dist=pars[10];
        camera={0,0,dist};
        cx=(x-x0)*ss-.5f;cy=(y-y0)*ss-.5f;focal=dist*scale*ss;
        depth.resize(w*h);fill(depth.begin(),depth.end(),0.f);
        rgb.resize(w*h);
        Mat cam=rz(roll)*rx(pitch)*ry(yaw);
        for(int i=-1;i<2;i++)for(int j=-1;j<2;j++)for(int k=-1;k<2;k++){
            if(i==0&&j==0&&k==0)continue;
            V pos={(float)i,(float)j,(float)k};
            Mat m=cam;
            if(spin==0&&k==1)m=m*rz(theta);
            if(spin==1&&i==1)m=m*rx(theta);
            V center=m*(pos*(1.f+gap));
            if(pars[11]!=0.f)m=m*rz(pars[11]*(i-j))*ry(pars[11]*k);
            for(int f=0;f<6;f++){
                bool face=pos.dot(axes[f])>.5f;
                int index=f*9+int(1-pos.dot(vs[f]))*3+int(1+pos.dot(us[f]));
                side(center,m*us[f],m*vs[f],m*axes[f],face?state[index]/9:-1,face?1.f:.63f);
            }
        }
        for(int j=0;j<hh;j++)for(int i=0;i<ww;i++){
            int o=(y0+j)*stride+x0+i,at=(j*w+i)*ss;
            if(ss==1){if(depth[at]>0)out[o]=rgb[at];continue;}
            auto sample=[this,out,o](int i){return depth[i]>0?rgb[i]:out[o];};
            uint32_t a=sample(at),b=sample(at+1),c=sample(at+w),d=sample(at+w+1);
            const uint32_t mask=0x00ff00ff;
            uint32_t rb=((a&mask)+(b&mask)+(c&mask)+(d&mask))>>2;
            uint32_t g=((a&0xff00)+(b&0xff00)+(c&0xff00)+(d&0xff00))>>2;
            out[o]=0xff000000|(rb&mask)|(g&0xff00);
        }
    }
};
extern "C" void cube(uint32_t* out,int width,int height,int samples,float* pars,uint8_t* state){
    static Render r;
    float b=pars[2]*(2.83f+1.95f*pars[6])+4.f;
    int x0=max(0,int(pars[0]-b)),y0=max(0,int(pars[1]-b));
    int x1=min(width,int(pars[0]+b)),y1=min(height,int(pars[1]+b));
    if(x0<x1&&y0<y1)r.draw(out,width,x0,y0,x1-x0,y1-y0,samples,pars,state);
}
