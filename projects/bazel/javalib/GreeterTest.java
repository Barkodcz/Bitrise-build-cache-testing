package com.showcase.bazel;

public final class GreeterTest {
  public static void main(String[] args) {
    if (!Greeter.greet().equals("hello from bazel java")) {
      throw new AssertionError("unexpected greeting");
    }
  }
}
