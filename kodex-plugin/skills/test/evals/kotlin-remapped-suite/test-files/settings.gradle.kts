rootProject.name = "shop"
include(":pricing", ":rates")
project(":rates").projectDir = file("components/pricing")
