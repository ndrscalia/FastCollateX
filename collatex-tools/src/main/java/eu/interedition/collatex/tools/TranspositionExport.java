/*
 * Copyright (c) 2015 The Interedition Development Group.
 *
 * This file is part of CollateX.
 *
 * CollateX is free software: you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * CollateX is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with CollateX.  If not, see <http://www.gnu.org/licenses/>.
 */

package eu.interedition.collatex.tools;

import eu.interedition.collatex.Token;
import eu.interedition.collatex.VariantGraph;
import eu.interedition.collatex.Witness;
import eu.interedition.collatex.simple.SimpleWitness;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

// PATCH (new file): collects the transpositions recorded in a variant graph as groups of tokens,
// in a stable order, so that JsonProcessor can write them next to the alignment table.
// This code only reads the graph.
final class TranspositionExport {

    private final Map<Witness, Map<Token, Integer>> positions = new HashMap<>();

    // One list per transposition: all tokens of the linked nodes, sorted by witness sigil, then by
    // position in the witness. The lists are sorted the same way by their tokens, so the output is the
    // same on every run (the graph keeps transpositions in hash sets, whose order can vary).
    List<List<Token>> groups(VariantGraph graph) {
        final List<List<Token>> groups = new ArrayList<>();
        for (Set<VariantGraph.Vertex> transposition : graph.transpositions()) {
            final List<Token> tokens = new ArrayList<>();
            for (VariantGraph.Vertex vertex : transposition) {
                tokens.addAll(vertex.tokens());
            }
            if (tokens.isEmpty()) {
                continue;
            }
            tokens.sort(this::compare);
            groups.add(tokens);
        }
        groups.sort((a, b) -> {
            for (int i = 0; i < Math.min(a.size(), b.size()); i++) {
                final int c = compare(a.get(i), b.get(i));
                if (c != 0) {
                    return c;
                }
            }
            return Integer.compare(a.size(), b.size());
        });
        return groups;
    }

    // 0-based position of the token in its witness's token list, or -1 if unknown
    int position(Token token) {
        final Witness witness = token.getWitness();
        if (!(witness instanceof SimpleWitness)) {
            return -1;
        }
        final Map<Token, Integer> index = positions.computeIfAbsent(witness, w -> {
            final Map<Token, Integer> m = new IdentityHashMap<>();
            final List<Token> tokens = ((SimpleWitness) w).getTokens();
            for (int i = 0; i < tokens.size(); i++) {
                m.put(tokens.get(i), i);
            }
            return m;
        });
        final Integer i = index.get(token);
        return i == null ? -1 : i;
    }

    private int compare(Token a, Token b) {
        final int c = Witness.SIGIL_COMPARATOR.compare(a.getWitness(), b.getWitness());
        return c != 0 ? c : Integer.compare(position(a), position(b));
    }
}