package eu.interedition.collatex.dekker.token_index;

import eu.interedition.collatex.Token;
import eu.interedition.collatex.VariantGraph;
import eu.interedition.collatex.Witness;
import eu.interedition.collatex.dekker.Match;
import eu.interedition.collatex.dekker.island.Coordinate;
import eu.interedition.collatex.dekker.island.Island;
import eu.interedition.collatex.util.VariantGraphRanking;

import java.util.*;
import java.util.stream.Collectors;

/**
 * Created by ronald on 4/26/15.
 */
public class TokenIndexToMatches {

    public static Set<Island> createMatches(TokenIndex tokenIndex, VariantGraph.Vertex[] vertex_array, VariantGraph g, Iterable<Token> w) {
        // we need the variant graph ranking for the projection in the vector space
        VariantGraphRanking ranking = VariantGraphRanking.of(g);
        // init result
        Set<Island> result = new HashSet<>();
        // based on the TokenIndex we build up the islands...
        // an island is a graph instance and a witness instance of the same block combined
        Witness witness = w.iterator().next().getWitness();
        int startTokenPositionForWitness = tokenIndex.getStartTokenPositionForWitness(witness);
        List<Block.Instance> instances = tokenIndex.getBlockInstancesForWitness(witness);
        SeenCombinations seenCombinations = new SeenCombinations();
        // we have to combine each instance in the witness with the other instances already present in the graph
        for (Block.Instance witnessInstance : instances) {
            // System.out.println("Debug creating matches for witness block instance: "+witnessInstance);
            // for every instance of a block in the witness we need to fetch the corresponding graph instances of the block
            // calculate graph block instances
            // fetch block
            Block block = witnessInstance.block;
            List<Block.Instance> allInstances = block.getAllInstances();
            List<Block.Instance> graphInstances = allInstances.stream().filter(instance -> instance.start_token < startTokenPositionForWitness).collect(Collectors.toList());
            // now for every graph block instance we have to create matches
            // for backwards compatibility reasons we do that with the Island and Coordinates classes
            for (Block.Instance graphInstance : graphInstances) {
                // PATCH: the token index yields the same combination (witness position, graph position,
                // length) many times. Each repetition builds an island equal to one already in
                // the result set, and HashSet.add then rejects it only after an expensive Island.equals().
                // Skipping repeats up front leaves the result set unchanged (add() keeps the first island).
                if (!seenCombinations.add(witnessInstance.start_token, graphInstance.start_token, block.length)) {
                    continue;
                }
                // we need to create an island for every block instance in the graph corresponding to this block instance in the witness
                Island island = new Island(witnessInstance);
                // for every matching token from the witness with a vertex in the graph we need to create a coordinate and
                // 1) add it to the island and 2) set the corresponding cell in the table
                // set the tokens and vertices on the table
                int graph_start_token = graphInstance.start_token;
                boolean skipIsland = false;
                for (int i = 0; i < block.length; i++) {
                    VariantGraph.Vertex v = vertex_array[graph_start_token+i];
                    if (v==null) {
                        throw new RuntimeException("Vertex is null for token \"+graph_start_token+i+\" that is supposed to be mapped to a vertex in the graph!");
                    }
                    Integer rankValue = ranking.apply(v);
                    if (rankValue == null) {
                        skipIsland = true;
                        break;
                    }
                    int column = rankValue - 1;
                    int witnessStartToken = witnessInstance.start_token + i;
                    int row = witnessStartToken - startTokenPositionForWitness;
                    // create coordinate and at it to the Island for the combination of graph block instance and witness block instance
                    // /*if (i == 0)*/ System.out.println("We go "+row + " "+column +" "+witnessStartToken);
                    Token token = tokenIndex.token_array[witnessStartToken];
                    Match match = new Match(v, token);
                    Coordinate coordinate = new Coordinate(row, column, match);
                    island.add(coordinate);
                }
                if (!skipIsland) {
                    result.add(island);
                }
            }
        }
        return result;
    }

    // PATCH: a set of combinations (witness start, graph start, length). Uses a primitive
    // open-addressing hash set of packed longs (fast, no boxing) but falls back to boxed keys for
    // positions/lengths too large to pack (e.g. for blocks longer than 65535 tokens, but I don't even
    // know if there are such large blocks in real life...)
    private static final class SeenCombinations {
        private long[] table = new long[1 << 16];
        private int size = 0;
        private final Set<List<Integer>> overflow = new HashSet<>();

        boolean add(int witnessStart, int graphStart, int length) {
            if (witnessStart < 0 || witnessStart >= (1 << 24) || graphStart < 0 || graphStart >= (1 << 24)
                    || length < 0 || length >= (1 << 16)) {
                return overflow.add(Arrays.asList(witnessStart, graphStart, length));
            }
            // +1 so that no valid key is 0, which marks an empty slot
            final long key = ((((long) witnessStart << 24) | graphStart) << 16 | length) + 1;
            if ((size + 1) * 2 > table.length) grow();
            return insert(table, key);
        }

        private boolean insert(long[] t, long key) {
            final int mask = t.length - 1;
            int i = mix(key) & mask;
            while (t[i] != 0) {
                if (t[i] == key) return false;
                i = (i + 1) & mask;
            }
            t[i] = key;
            if (t == table) size++;
            return true;
        }

        private void grow() {
            final long[] old = table;
            table = new long[old.length * 2];
            for (long k : old) {
                if (k != 0) {
                    final int mask = table.length - 1;
                    int i = mix(k) & mask;
                    while (table[i] != 0) i = (i + 1) & mask;
                    table[i] = k;
                }
            }
        }

        private static int mix(long x) {
            x *= 0x9E3779B97F4A7C15L;
            return (int) (x ^ (x >>> 32));
        }
    }
}
