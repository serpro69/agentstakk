package example

import kotlin.test.Test
import kotlin.test.assertEquals

class LabelTest {
    @Test
    fun blankName() {
        assertEquals("Guest", label("   "))
    }
}
