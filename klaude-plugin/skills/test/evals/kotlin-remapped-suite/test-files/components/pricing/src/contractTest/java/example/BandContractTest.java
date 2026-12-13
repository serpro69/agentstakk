package example;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

class BandContractTest {
    @Test
    void belowThreshold() {
        assertEquals("standard", new Band().label(9));
    }

    @Test
    void atThreshold() {
        assertEquals("bulk", new Band().label(10));
    }
}
