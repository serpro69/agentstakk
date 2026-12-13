package example;

public interface Directory {
    /** Returns the stored name (possibly blank), or null if the ID is unknown. */
    String lookup(String id);
}
