#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
static int64_t mix(int64_t n,int64_t seed) {
    int64_t x=seed;
    for(int64_t i=0;i<n;i++){
        x=(x*1664525+1013904223)&2147483647;
        x=x^(x>>11);
    }
    return x;
}
int main(int argc,char **argv){
    int64_t n=argc>1?atoll(argv[1]):60000000;
    printf("%lld\n",(long long)mix(n,12345));
    return 0;
}
