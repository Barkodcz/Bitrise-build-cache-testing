#include <cstdio>
#include "core/core.h"
#include "leaf/leaf.h"
int main() {
  printf("core=%d leaf=%s\n", core_value(), leaf_value());
  return 0;
}
