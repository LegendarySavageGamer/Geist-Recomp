#include <cstdio>
#include <cstdint>
#include <cstring>
#include <cstdlib>
#include <vector>
#include <algorithm>
static uint32_t sz(int bpp,uint32_t w,uint32_t h){uint32_t bw=bpp==4?8:(bpp==8?8:4),bh=bpp==4?8:4;uint32_t nb=((w+bw-1)/bw)*((h+bh-1)/bh);return nb*(bpp==32?64:32);}
int main(int c,char**v){FILE*f=fopen(v[1],"rb");long long off=atoll(v[2]),len=atoll(v[3]);int step=c>4?atoi(v[4]):32;std::vector<uint8_t>b(len+65536*2,0);fseek(f,off,SEEK_SET);if(fread(b.data(),1,len,f)!=(size_t)len)return 1;
 const uint64_t want[2]={0xe78f57938ded0705ull,0xce5cc52563a73c3cull};constexpr uint64_t K=0x100000001b3ull;
 std::vector<uint32_t> sizes;int bpps[4]={4,8,16,32};uint32_t dims[2]={128,32};
 for(uint32_t d:dims)for(int bp:bpps){uint32_t t=0,w=d,h=d;for(int l=0;l<8;l++){t+=sz(bp,w,h);sizes.push_back(t);w=w>1?w/2:1;h=h>1?h/2:1;}}
 std::sort(sizes.begin(),sizes.end());sizes.erase(std::unique(sizes.begin(),sizes.end()),sizes.end());uint32_t mx=sizes.back();
 for(size_t o=0;o+64<=(size_t)len;o+=step){uint64_t h0=0xcbf29ce484222325ull,h1=h0^0x9e3779b97f4a7c15ull,h2=h0^0x3c6ef372fe94f82bull,h3=h0^0xdaa66d2b78dd3b40ull;size_t si=0;const uint8_t*p=b.data()+o;
  for(uint32_t i=0;i<mx && o+i<(size_t)len;i+=32){uint64_t w0,w1,w2,w3;memcpy(&w0,p+i,8);memcpy(&w1,p+i+8,8);memcpy(&w2,p+i+16,8);memcpy(&w3,p+i+24,8);h0=(h0^w0)*K;h0^=h0>>29;h1=(h1^w1)*K;h1^=h1>>29;h2=(h2^w2)*K;h2^=h2>>29;h3=(h3^w3)*K;h3^=h3>>29;
   while(si<sizes.size()&&sizes[si]==i+32){uint64_t x=(h0^(h1*K))^((h2^(h3*K))*K);for(int k=0;k<2;k++)if(x==want[k])printf("FOUND %016llx at file+%zu size %u\n",(unsigned long long)x,o,sizes[si]);si++;}
   if(si>=sizes.size())break;}}
 printf("done\n");}
