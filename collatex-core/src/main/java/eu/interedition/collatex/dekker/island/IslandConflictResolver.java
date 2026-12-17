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

package eu.interedition.collatex.dekker.island;

import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.SortedMap;
import java.util.TreeMap;
import java.util.logging.Logger;

/**
 * @author Ronald Haentjens Dekker
 * @author Bram Buitendijk
 * @author Meindert Kroese
 */
public class IslandConflictResolver {
    Logger LOG = Logger.getLogger(IslandConflictResolver.class.getName());
    // fixed islands contains all the islands that are selected for the final alignment
    private final IslandSelection selection;

    public IslandConflictResolver(IslandSelection collection) {
        selection = collection;
    }

    /*
     * Create a non-conflicting version by simply taken all the islands that do
     * not conflict with each other, largest first.
     */
    public IslandSelection createNonConflictingVersion() {
        List<Island> possibleIslands;
        do {
            possibleIslands = selection.getPossibleIslands();
            // check the possible islands of a certain size against each other.
            if (possibleIslands.size() == 1) {
                selection.addIsland(possibleIslands.get(0));
            } else if (possibleIslands.size() > 1) {
                Map<IslandCompetition, List<Island>> analysis = analyzeConflictsBetweenPossibleIslands(possibleIslands);
                resolveConflictsBySelectingPreferredIslands(selection, analysis);
            }
        }
        while (!possibleIslands.isEmpty());
        return selection;
    }

    /*
     * This method analyzes the relationship between all the islands of the same
     * size that have yet to be selected. They can compete with one another
     * (choosing one locks out the other), some of them can be on the ideal line.
     *
     * Parameters: the size of the islands that you want to analyze
     */
    public Map<IslandCompetition, List<Island>> analyzeConflictsBetweenPossibleIslands(List<Island> possibleIslands) {
        Map<IslandCompetition, List<Island>> conflictMap = new HashMap<>();
        Set<Island> competingIslands = getCompetingIslands(possibleIslands);
        for (Island island : competingIslands) {
            if (selection.doesCandidateLayOnVectorOfCommittedIsland(island)) {
                conflictMap.computeIfAbsent(IslandCompetition.CompetingIslandAndOnIdealIine, c -> new ArrayList<>()).add(island);
            } else {
                conflictMap.computeIfAbsent(IslandCompetition.CompetingIsland, c -> new ArrayList<>()).add(island);
            }
        }
        for (Island island : getNonCompetingIslands(possibleIslands, competingIslands)) {
            conflictMap.computeIfAbsent(IslandCompetition.NonCompetingIsland, c -> new ArrayList<>()).add(island);
        }
        return conflictMap;
    }

    /*
     * The preferred Islands are directly added to the result Archipelago
     * If we want to
     * re-factor this into a pull construction rather then a push construction
     * we have to move this code out of this method and move it to the caller
     * class
     */
    private void resolveConflictsBySelectingPreferredIslands(IslandSelection selection, Map<IslandCompetition, List<Island>> islandConflictMap) {
        // First select competing islands that are on the ideal line
        LOG.fine("addBestOfCompeting with competingIslandsOnIdealLine");
        makeDistanceMap(islandConflictMap.getOrDefault(IslandCompetition.CompetingIslandAndOnIdealIine, Collections.emptyList()))
            .values().stream()
            .flatMap(List::stream).filter(ci1 -> selection.isIslandPossibleCandidate(ci1))
            .forEach(selection::addIsland);

        // Second select other competing islands
        LOG.fine("addBestOfCompeting with otherCompetingIslands");
        makeDistanceMap(islandConflictMap.getOrDefault(IslandCompetition.CompetingIsland, Collections.emptyList()))
            .values().stream()
            .flatMap(List::stream).filter(ci -> selection.isIslandPossibleCandidate(ci))
            .forEach(selection::addIsland);

        // Third select non competing islands
        LOG.fine("add non competing islands");
        islandConflictMap.getOrDefault(IslandCompetition.NonCompetingIsland, Collections.emptyList())
            .forEach(selection::addIsland);
    }

    // TODO: This method calculates the distance from the ideal line
    // TODO: by calculating the ratio x/y.
    // TODO: but the ideal line may have moved (due to additions/deletions).
    private SortedMap<Double, List<Island>> makeDistanceMap(Collection<Island> competingIslands) {
        SortedMap<Double, List<Island>> distanceMap = new TreeMap<>();
        for (Island isl : competingIslands) {
            Coordinate leftEnd = isl.getLeftEnd();
            double ratio = ((leftEnd.column + 1) / (double) (leftEnd.row + 1));
            double b2 = Math.log(ratio) / Math.log(2);
            double distanceToIdealLine = Math.abs(b2);
            distanceMap.computeIfAbsent(distanceToIdealLine, d -> new ArrayList<>()).add(isl);
        }
        return distanceMap;
    }

    // PATCH: original compaired every islands-pair (again, quadratic),
    // but two islands only compete if they share a row or a column – if
    // I am understanding correctly..
    // Output should stay identical because iteration order on a HashSet
    // depends on insertion order and the islands are added to it
    // in the same order as in the original
    private Set<Island> getNonCompetingIslands(List<Island> islands, Set<Island> competingIslands) {
        Set<Island> nonCompetingIslands = new HashSet<>(islands);
        nonCompetingIslands.removeAll(competingIslands);
        return nonCompetingIslands;
    }


    private Set<Island> getCompetingIslands(List<Island> islands) {
        final Map<Integer, List<Integer>> byRow = new HashMap<>();
        final Map<Integer, List<Integer>> byCol = new HashMap<>();
        final List<List<List<Integer>>> lines = new ArrayList<>(islands.size());

        for (int i = 0; i < islands.size(); i++) {
            final Set<Integer> rows = new LinkedHashSet<>();
            final Set<Integer> cols = new LinkedHashSet<>();
            for (Coordinate c: islands.get(i)) {
                rows.add(c.row);
                cols.add(c.column);
            }
            final List<List<Integer>> islandLines = new ArrayList<>(rows.size() + cols.size());
            for (Integer r: rows) {
                final List<Integer> l = byRow.computeIfAbsent(r, x -> new ArrayList<>());
                l.add(i); // i increases and stays sorted
                islandLines.add(l);
            }
            for (Integer c: cols) {
                final List<Integer> l = byCol.computeIfAbsent(c, x -> new ArrayList<>());
                l.add(i);
                islandLines.add(l);
            }
            lines.add(islandLines);
        }
        final List<long[]> events = new ArrayList<>();
        for (int i = 0; i < islands.size(); i++) {
            int below = Integer.MAX_VALUE;
            int above = Integer.MAX_VALUE;
            for (List<Integer> l: lines.get(i)) {
                if (l.size() < 2) continue;
                if (l.get(0) < i) below = Math.min(below, l.get(0));
                final int pos = Collections.binarySearch(l, i);
                if (pos + 1 < l.size()) above = Math.min(above, l.get(pos+1));
            }
            if (below != Integer.MAX_VALUE) {
                events.add(new long[] { below, i, 1, i });
            } else if (above != Integer.MAX_VALUE) {
                events.add(new long[] { i, above, 0, i });
            }
        }
        events.sort((a, b) -> {
            for (int x = 0; x < 3; x++) {
                if (a[x] != b[x]) return Long.compare(a[x], b[x]);
            }
            return 0;
        });

        final Set<Island> competingIslands = new HashSet<>();
        for (long[] e: events) {
            competingIslands.add(islands.get((int) e[3]));
        }
        return competingIslands;
    }
}