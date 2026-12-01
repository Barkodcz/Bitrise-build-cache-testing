#include <cassert>
#include "core/core.h"
#include "leaf/leaf.h"
int main() {
  assert(core_value() == 42);
  assert(leaf_value() != nullptr);
  return 0;
}
