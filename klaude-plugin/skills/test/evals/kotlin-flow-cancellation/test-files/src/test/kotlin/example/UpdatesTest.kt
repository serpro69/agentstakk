package example

import kotlinx.coroutines.flow.toList
import kotlinx.coroutines.test.runTest
import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Test

class UpdatesTest {
    @Test
    fun completesNormally() = runTest {
        var closes = 0
        assertEquals(listOf("loading", "ready"), updates { closes++ }.toList())
        assertEquals(1, closes)
    }
}
