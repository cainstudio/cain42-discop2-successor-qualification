/* DISCOP-2 Successor Engine (separate versioned workspace; historical engine.c untouched).
 * Same 47-primitive integer-list DSL semantics as DISCOP-1 for exact apples-to-apples
 * comparison against frozen A_PLAIN and B_HAND baselines, plus two clean architectural
 * extensions:
 *   1. Optional in-place primitive priority ordering (prio[NF]) — no pool restart, no
 *      completeness loss, exact same op cost per primitive call.
 *   2. Exact-inverse synthesis uses standard mode=0 supervision ((y, v) -> S), enabling
 *      Round-1 exact inverses (ops->nr > 0) to participate directly in Round-2 inverse
 *      synthesis via bidirectional goal regression.
 * Every primitive application costs 1 op; every macro or regression step costs its body size.
 */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#define ML 64
#define MX 999
#define NEX 24
enum {I=0,L=1};
typedef struct{int n; int16_t v[ML];} V;
enum {LEN,HEAD,LAST,MAXI,MINI,SUM,MODE,NTH,COUNT,INDEX,ADD,SUB,MUL,DIVI,MODI,
 TAIL,INIT,REV,SORT,UNIQ,DEDUP,CUMSUM,DIFF,SINGLE,RUNS,TAKE,DROP,CONS,APP,FGT,FLT,FEQ,FNE,MADD,MMUL,MMOD,MDIV,MEQ,POS,EVERY,ROT,REP,RANGE,CONCAT,ZADD,ZMAX,ZMUL,NF};
static const struct{int ar,a,b,r;} SG[NF]={
 {1,L,0,I},{1,L,0,I},{1,L,0,I},{1,L,0,I},{1,L,0,I},{1,L,0,I},{1,L,0,I},{2,I,L,I},{2,I,L,I},{2,I,L,I},{2,I,I,I},{2,I,I,I},{2,I,I,I},{2,I,I,I},{2,I,I,I},
 {1,L,0,L},{1,L,0,L},{1,L,0,L},{1,L,0,L},{1,L,0,L},{1,L,0,L},{1,L,0,L},{1,L,0,L},{1,I,0,L},{1,L,0,L},
 {2,I,L,L},{2,I,L,L},{2,I,L,L},{2,I,L,L},{2,I,L,L},{2,I,L,L},{2,I,L,L},{2,I,L,L},{2,I,L,L},{2,I,L,L},{2,I,L,L},{2,I,L,L},{2,I,L,L},{2,I,L,L},{2,I,L,L},{2,I,L,L},
 {2,I,I,L},{2,I,I,L},{2,L,L,L},{2,L,L,L},{2,L,L,L},{2,L,L,L}};
int nfn(void){return NF;}
int sig(int f,int k){return k==0?SG[f].ar:k==1?SG[f].a:k==2?SG[f].b:SG[f].r;}
static int cmp(const void*a,const void*b){return *(int16_t*)a-*(int16_t*)b;}
static inline int mod_(int a,int b){int r=a%b;return r<0?r+b:r;}
static int ap(int f,const V*a,const V*b,V*o){
 int k=a->v[0],i,s=0; const V*l=SG[f].ar==2?b:a; int n=l->n; o->n=0;
#define OUT(x) do{int _x=(x); if(_x>MX||_x<-MX||o->n>=ML)return 0; o->v[o->n++]=_x;}while(0)
 switch(f){
 case LEN:OUT(n);break; case HEAD:if(!n)return 0;OUT(l->v[0]);break; case LAST:if(!n)return 0;OUT(l->v[n-1]);break;
 case MAXI:case MINI:if(!n)return 0;s=l->v[0];for(i=1;i<n;i++)if(f==MAXI?l->v[i]>s:l->v[i]<s)s=l->v[i];OUT(s);break;
 case SUM:for(i=0;i<n;i++)s+=l->v[i];OUT(s);break;
 case MODE:{int best=0,bc=0;for(i=0;i<n;i++)if(l->v[i]){int c=0;for(int j=0;j<n;j++)c+=l->v[j]==l->v[i];if(c>bc){bc=c;best=l->v[i];}}if(!bc)return 0;OUT(best);break;}
 case NTH:if(k<1||k>n)return 0;OUT(l->v[k-1]);break; case COUNT:for(i=0;i<n;i++)s+=l->v[i]==k;OUT(s);break;
 case INDEX:for(i=0;i<n&&l->v[i]!=k;i++);if(i==n)return 0;OUT(i+1);break;
 case ADD:OUT(k+b->v[0]);break;case SUB:OUT(k-b->v[0]);break;case MUL:OUT(k*b->v[0]);break;
 case DIVI:if(!b->v[0])return 0;OUT(k/b->v[0]);break;case MODI:if(b->v[0]<1)return 0;OUT(mod_(k,b->v[0]));break;
 case TAIL:if(!n)return 0;for(i=1;i<n;i++)OUT(l->v[i]);break;case INIT:if(!n)return 0;for(i=0;i<n-1;i++)OUT(l->v[i]);break;
 case REV:for(i=n-1;i>=0;i--)OUT(l->v[i]);break;case SORT:*o=*l;qsort(o->v,n,2,cmp);break;
 case UNIQ:for(i=0;i<n;i++){int j=0;for(;j<o->n&&o->v[j]!=l->v[i];j++);if(j==o->n)OUT(l->v[i]);}break;
 case DEDUP:for(i=0;i<n;i++)if(!i||l->v[i]!=l->v[i-1])OUT(l->v[i]);break;
 case CUMSUM:for(i=0;i<n;i++){s+=l->v[i];OUT(s);}break;case DIFF:for(i=1;i<n;i++)OUT(l->v[i]-l->v[i-1]);break;
 case SINGLE:OUT(k);break;case RUNS:for(i=0;i<n;){int j=i;while(j<n&&l->v[j]==l->v[i])j++;OUT(j-i);i=j;}break;
 case TAKE:if(k<0)return 0;for(i=0;i<n&&i<k;i++)OUT(l->v[i]);break;case DROP:if(k<0)return 0;for(i=k;i<n;i++)OUT(l->v[i]);break;
 case CONS:OUT(k);for(i=0;i<n;i++)OUT(l->v[i]);break;case APP:for(i=0;i<n;i++)OUT(l->v[i]);OUT(k);break;
 case FGT:for(i=0;i<n;i++)if(l->v[i]>k)OUT(l->v[i]);break;case FLT:for(i=0;i<n;i++)if(l->v[i]<k)OUT(l->v[i]);break;
 case FEQ:for(i=0;i<n;i++)if(l->v[i]==k)OUT(l->v[i]);break;case FNE:for(i=0;i<n;i++)if(l->v[i]!=k)OUT(l->v[i]);break;
 case MADD:for(i=0;i<n;i++)OUT(l->v[i]+k);break;case MMUL:for(i=0;i<n;i++)OUT(l->v[i]*k);break;
 case MMOD:if(k<1)return 0;for(i=0;i<n;i++)OUT(mod_(l->v[i],k));break;case MDIV:if(!k)return 0;for(i=0;i<n;i++)OUT(l->v[i]/k);break;
 case MEQ:for(i=0;i<n;i++)OUT(l->v[i]==k);break;case POS:for(i=0;i<n;i++)if(l->v[i]==k)OUT(i+1);break;
 case EVERY:if(k<1)return 0;for(i=0;i<n;i+=k)OUT(l->v[i]);break;case ROT:for(i=0;i<n;i++)OUT(l->v[mod_(i-k,n)]);break;
 case REP:if(b->v[0]<0)return 0;for(i=0;i<b->v[0];i++)OUT(k);break;
 case RANGE:for(i=k;i<=b->v[0];i++)OUT(i);break;
 case CONCAT:for(i=0;i<a->n;i++)OUT(a->v[i]);for(i=0;i<n;i++)OUT(l->v[i]);break;
 case ZADD:case ZMAX:case ZMUL:if(a->n!=n)return 0;for(i=0;i<n;i++)OUT(f==ZADD?a->v[i]+l->v[i]:f==ZMUL?a->v[i]*l->v[i]:a->v[i]>l->v[i]?a->v[i]:l->v[i]);break;
 default:return 0;}
 return 1;}
static int evt(const int**p,const V*const*arg,V*o){
 int t=*(*p)++; if(t>=200){*o=*arg[t-200];return 1;} if(t>=100){o->n=1;o->v[0]=t-100;return 1;}
 V a,b; if(!evt(p,arg,&a))return 0; b.n=0; if(SG[t].ar==2&&!evt(p,arg,&b))return 0; return ap(t,&a,&b,o);}
int eval_tree(const int*t,int nin,const int16_t*data,const int*lens,int*out){
 V in[3];const V*a[3];for(int j=0;j<nin;j++){in[j].n=lens[j];memcpy(in[j].v,data+j*ML,2*ML);a[j]=&in[j];}
 V o;if(!evt(&t,a,&o))return -1;for(int i=0;i<o.n;i++)out[i]=o.v[i];return o.n;}
typedef struct{int f,a,b; uint8_t ty,c; uint32_t off; uint64_t h;} Ent;
typedef struct{int nin,ty[3],nex; const int16_t*in; const int*len; const int16_t*y; const int*ylen;} Task;
typedef struct{
 int nm; const int*mt,*mo,*mar,*ma,*mb,*mr,*msz;
 int nr; const int*rh,*rslot,*rvt,*rt,*ro,*rsz;
 const uint8_t*on;
 const int*prio; /* optional length NF: higher priority enumerated earlier within each cost level */
} Ops;
#define MAXE 400000
#define AR (96<<20)
#define HB 20
typedef struct{int g,r,v; uint32_t off; uint64_t h; int depth,done;} Goal;
static Ent*E;static int16_t*A;static int*HT;static int nE;static uint32_t nA;static Goal G[4096];static int nG;static int X;
static int*Lst[2][24];static int nL[2][24],cL[2][24];
static uint64_t hv(const V*v,int ty){uint64_t h=1469598103934665603ULL+ty;for(int x=0;x<X;x++){h=(h^(v[x].n+77))*1099511628211ULL;for(int i=0;i<v[x].n;i++)h=(h^(uint16_t)v[x].v[i])*1099511628211ULL;}h^=h>>29;return h?h:1;}
static uint32_t put(const V*v){uint32_t o=nA;for(int x=0;x<X;x++){A[nA++]=v[x].n;memcpy(A+nA,v[x].v,2*v[x].n);nA+=v[x].n;}return o;}
static void get(uint32_t o,V*v){for(int x=0;x<X;x++){v[x].n=A[o++];memcpy(v[x].v,A+o,2*v[x].n);o+=v[x].n;}}
static int find(uint64_t h){for(uint32_t i=h&((1<<HB)-1);HT[i]>=0;i=(i+1)&((1<<HB)-1))if(E[HT[i]].h==h)return HT[i];return -1;}
static const Ops*O;
static int call(int f,const V*a,const V*b,V*o){
 if(f<1000){for(int x=0;x<X;x++)if(!ap(f,a+x,b?b+x:a+x,o+x))return 0;return 1;}
 int m=f-1000;for(int x=0;x<X;x++){const V*g[2]={a+x,b?b+x:a+x};const int*t=O->mt+O->mo[m];if(!evt(&t,g,o+x))return 0;}return 1;}
static int add(const V*v,int ty,int c,int f,int a,int b){
 uint64_t h=hv(v,ty);if(find(h)>=0)return -1;if(nE>=MAXE-1||nA+X*(ML+1)>AR/2)return -2;
 Ent*e=&E[nE];e->f=f;e->a=a;e->b=b;e->ty=ty;e->c=c;e->h=h;e->off=put(v);
 uint32_t i=h&((1<<HB)-1);while(HT[i]>=0)i=(i+1)&((1<<HB)-1);HT[i]=nE;
 if(nL[ty][c]==cL[ty][c]){cL[ty][c]=cL[ty][c]?2*cL[ty][c]:256;Lst[ty][c]=realloc(Lst[ty][c],4*cL[ty][c]);}
 Lst[ty][c][nL[ty][c]++]=nE;return nE++;}
static int emit(int e,int*o,int n,int cap);
static int emac(const int**p,const int*arg,int*o,int n,int cap){
 int t=*(*p)++;if(n>=cap)return cap;if(t>=200)return emit(arg[t-200],o,n,cap);
 o[n++]=t;if(t>=100)return n;n=emac(p,arg,o,n,cap);if(SG[t].ar==2)n=emac(p,arg,o,n,cap);return n;}
static int emit(int e,int*o,int n,int cap){
 if(n>=cap)return cap;Ent*q=&E[e];if(q->f<0){o[n++]=q->a;return n;}
 if(q->f>=1000){const int*t=O->mt+O->mo[q->f-1000];int g[2]={q->a,q->b};return emac(&t,g,o,n,cap);}
 o[n++]=q->f;n=emit(q->a,o,n,cap);if(SG[q->f].ar==2)n=emit(q->b,o,n,cap);return n;}
static int emitg(int g,int e,int*o,int cap){
 static int t1[4096],t2[4096];int n=emit(e,t1,0,cap);
 while(G[g].r>=0&&n<cap){
  int r=G[g].r,h=O->rh[r],sl=O->rslot[r],m=0;
  if(h<1000){
   t2[m++]=h;if(SG[h].ar==2&&sl==1)m=emit(G[g].v,t2,m,cap);
   if(m+n>=cap)return cap;memcpy(t2+m,t1,4*n);m+=n;
   if(SG[h].ar==2&&sl==0)m=emit(G[g].v,t2,m,cap);
  }else{
   const int*t=O->mt+O->mo[h-1000];int len=O->msz[h-1000];
   for(int i=0;i<len&&m<cap;i++){
    if(t[i]>=200){if(t[i]-200==sl){if(m+n>=cap)return cap;memcpy(t2+m,t1,4*n);m+=n;}else m=emit(G[g].v,t2,m,cap);}
    else t2[m++]=t[i];
   }
  }
  if(m>=cap)return cap;memcpy(t1,t2,4*m);n=m;g=G[g].g;
 }
 memcpy(o,t1,4*n);return n;}
/* mode 0: supervised synthesis (target y) WITH optional goal regression (ops->nr > 0).
 * mode 1: legacy right-inverse search (for ablations comparing unscreened mode=1 vs exact mode=0).
 * stats: [0]=ops [1]=used_regression [2]=pool_size [3]=goals_created */
int solve(const Task*T,const Ops*ops,long budget,int maxc,int ncon,int mode,int ih,int islot,uint32_t seed,int*out,int cap,long*stats){
 if(!E){E=malloc(sizeof(Ent)*MAXE);A=malloc(AR);HT=malloc(4<<HB);}
 memset(HT,255,4<<HB);O=ops;X=T->nex;nE=0;nA=0;nG=0;memset(nL,0,sizeof nL);
 long ops_n=0;int res=0;static V a[NEX],b[NEX],o[NEX],s[NEX],w[NEX];stats[1]=0;
 static V yv[NEX],in0[NEX],in1[NEX];
 if(!mode){for(int x=0;x<X;x++){yv[x].n=T->ylen[x];memcpy(yv[x].v,T->y+x*ML,2*ML);}G[0]=(Goal){-1,-1,-1,put(yv),hv(yv,L),0,0};nG=1;}
#define CHECK(id) do{if((id)>=0&&E[id].ty==L){if(!mode){for(int g=0;g<nG;g++)if(G[g].h==E[id].h){res=emitg(g,id,out,cap);stats[1]=g>0;goto end;}}\
  else if(E[id].c>1){get(E[id].off,s);int hv_=T->nin>1;ops_n++;int ok=islot==1?call(ih,hv_?in1:s,hv_?s:NULL,w):call(ih,s,hv_?in1:NULL,w);int d=0;for(int x=0;ok&&x<X;x++){ok=w[x].n==in0[x].n&&!memcmp(w[x].v,in0[x].v,2*w[x].n);d+=s[x].n!=in0[x].n||memcmp(s[x].v,in0[x].v,2*s[x].n);}if(ok&&2*d>=X){res=emit(id,out,0,cap);goto end;}}}}while(0)
 for(int j=0;j<T->nin;j++){for(int x=0;x<X;x++){a[x].n=T->len[j*X+x];memcpy(a[x].v,T->in+(j*X+x)*ML,2*ML);if(j==0)in0[x]=a[x];else in1[x]=a[x];}int id=add(a,T->ty[j],1,-1,200+j,0);CHECK(id);}
 for(int k=0;k<ncon;k++){for(int x=0;x<X;x++){a[x].n=1;a[x].v[0]=k;}add(a,I,1,-1,100+k,0);}
 {int ord[NF+256],nf=0;for(int f=0;f<NF;f++)if(!ops->on||ops->on[f])ord[nf++]=f;for(int m=0;m<ops->nm;m++)ord[nf++]=1000+m;
  uint32_t r=seed*2654435761u+1;for(int i=nf-1;i>0;i--){r^=r<<13;r^=r>>17;r^=r<<5;int j=r%(i+1),t=ord[i];ord[i]=ord[j];ord[j]=t;}
  /* Stable insertion sort by descending prio if ops->prio is provided (preserves randomized tie-breaking) */
  if(ops->prio){
   for(int i=1;i<nf;i++){
    int key=ord[i], kp=(key<NF?ops->prio[key]:0), j=i-1;
    while(j>=0 && (ord[j]<NF?ops->prio[ord[j]]:0) < kp){ord[j+1]=ord[j]; j--;}
    ord[j+1]=key;
   }
  }
  long rops=0;
  for(int c=2;c<=maxc;c++){
   if(!mode&&ops->nr){
    for(int g=0;g<nG;g++)if(G[g].depth<3){get(G[g].off,a);
     for(int R=0;R<ops->nr;R++){int vt=ops->rvt[R],lim=c-1>3?3:c-1;
      for(int vc=vt<0?0:1;vc<=(vt<0?0:lim);vc++){ if(G[g].done>=c-1&&vc<c-1)continue; if(vt<0&&G[g].done>0)continue;
       int cnt=vt<0?1:nL[vt][vc];for(int q=0;q<cnt;q++){if(ops_n>=budget)goto end;if(rops*10>4*(ops_n+2000))goto rdone;int ve=vt<0?-1:Lst[vt][vc][q];if(ve>=0)get(E[ve].off,b);
        ops_n+=ops->rsz[R];rops+=ops->rsz[R];int ok=1;for(int x=0;x<X&&ok;x++){const V*ar[2]={a+x,ve>=0?b+x:a+x};const int*t=ops->rt+ops->ro[R];ok=evt(&t,ar,s+x);}if(!ok)continue;
        int hc=ops->rh[R]>=1000?ops->msz[ops->rh[R]-1000]:1;ops_n+=hc;rops+=hc;
        ok=ve<0?call(ops->rh[R],s,NULL,w):ops->rslot[R]==1?call(ops->rh[R],b,s,w):call(ops->rh[R],s,b,w);
        for(int x=0;x<X&&ok;x++)ok=w[x].n==a[x].n&&!memcmp(w[x].v,a[x].v,2*w[x].n);if(!ok)continue;
        uint64_t h=hv(s,L);int dup=0;for(int z=0;z<nG&&!dup;z++)dup=G[z].h==h;if(dup||nG>=4000||nA+X*(ML+1)>AR/2)continue;
        G[nG]=(Goal){g,R,ve,put(s),h,G[g].depth+1,0};nG++;int hit=find(h);if(hit>=0&&E[hit].ty==L){res=emitg(nG-1,hit,out,cap);stats[1]=1;goto end;}}}}
     G[g].done=c-1;}
    rdone:;}
   for(int i=0;i<nf;i++){int f=ord[i],ar,ta,tb,tr,sz;if(f<1000){ar=SG[f].ar;ta=SG[f].a;tb=SG[f].b;tr=SG[f].r;sz=1;}else{int m=f-1000;ar=ops->mar[m];ta=ops->ma[m];tb=ops->mb[m];tr=ops->mr[m];sz=ops->msz[m];}
    if(ar==1){int n=nL[ta][c-1];for(int p=0;p<n;p++){if(ops_n>=budget)goto end;int e=Lst[ta][c-1][p];get(E[e].off,a);ops_n+=sz;if(call(f,a,NULL,o)){int id=add(o,tr,c,f,e,0);if(id==-2)goto end;CHECK(id);}}}
    else for(int ca=1;ca<c-1;ca++){int cb=c-1-ca;int na=nL[ta][ca],nb=nL[tb][cb];for(int p=0;p<na;p++){int e1=Lst[ta][ca][p];get(E[e1].off,a);for(int q=0;q<nb;q++){if(ops_n>=budget)goto end;int e2=Lst[tb][cb][q];get(E[e2].off,b);ops_n+=sz;if(call(f,a,b,o)){int id=add(o,tr,c,f,e1,e2);if(id==-2)goto end;CHECK(id);}}}}
   }}}
end: stats[0]=ops_n;stats[2]=nE;stats[3]=nG;return res;}
