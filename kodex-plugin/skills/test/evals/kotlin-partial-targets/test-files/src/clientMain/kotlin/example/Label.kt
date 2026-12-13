package example

fun label(name: String): String = name.trim().ifEmpty { "Guest" }
