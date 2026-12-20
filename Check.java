import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

public class Check {
    interface Rule {
        String failure(long[] brief, long[] audio);
    }

    static abstract class NamedRule implements Rule {
        final String code;

        NamedRule(String code) { this.code = code; }
        abstract boolean accepts(long[] brief, long[] audio);

        public String failure(long[] brief, long[] audio) {
            return accepts(brief, audio) ? "" : code;
        }
    }

    static class Exact extends NamedRule {
        final int index;

        Exact(String name, int index) {
            super(name);
            this.index = index;
        }

        boolean accepts(long[] brief, long[] audio) {
            return brief[index] == audio[index];
        }
    }

    static class Duration extends NamedRule {
        Duration() { super("DURATION"); }

        boolean accepts(long[] brief, long[] audio) {
            long error = Math.abs(audio[3] - brief[3] * audio[0]);
            return error <= audio[0] / 100;
        }
    }

    public static void main(String[] args) {
        if (args.length != 8) {
            throw new IllegalArgumentException("Expected brief and audio (4 integers each)");
        }
        long[] values = Arrays.stream(args).mapToLong(Integer::parseInt).toArray();
        long[] brief = Arrays.copyOfRange(values, 0, 4);
        long[] audio = Arrays.copyOfRange(values, 4, 8);
        List<Rule> rules = List.of(new Exact("RATE", 0), new Exact("CHANNELS", 1),
                                   new Exact("BITS", 2), new Duration());
        List<String> failures = new ArrayList<>();
        for (Rule rule : rules) {
            String failure = rule.failure(brief, audio);
            if (!failure.isEmpty()) { failures.add(failure); }
        }
        System.out.println(failures.isEmpty() ? "PASS" : String.join(",", failures));
    }
}
