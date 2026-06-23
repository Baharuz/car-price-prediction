#include <stdio.h>
#include <stdlib.h>  
#include "utility.h"
#include<stdlib.h>
typedef struct Data {
    int x, y;
    double d;
}
int main()
{
    int ch = 'X';
    while (isupper(ch)){
        ch = getchar();
        putchar(ch);
    }
}