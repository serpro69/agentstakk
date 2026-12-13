package example

class Band {
    fun label(units: Int): String = if (units >= 10) "bulk" else "standard"
}
