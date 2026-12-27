package com.drinkdj.optimiser;

import java.io.BufferedReader;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;

import static com.drinkdj.optimiser.OptimiserConstants.*;

/*
Immutable, precomputed catalog arrays and flattened (candidate, pour_ml) evaluation grid.
*/
public final class CatalogCache {

    public record PairCompatibility(String firstIngredient, String secondIngredient, double compatibility) {}

    public final List<String> names;
    public final Map<String, Integer> nameToIdx;
    public final double[] sigma;
    public final double[][] flavors; // [nCatalog][8]
    public final double[] intensity;
    public final double[] liquid;
    public final double[] medianMl;
    public final double[] q25Ml;
    public final double[] q75Ml;
    public final boolean[] isSpirit;
    public final boolean[] isMixer;
    public final double[][] compatMatrix; // [nCatalog][nCatalog]
    public final double[] rowMeans;
    public final double globalMean;
    public final int[] qMins;
    public final int[] qMaxs;

    // Flattened candidate-pour grid: index g in [offsets[i], offsets[i + 1])
    public final int[] offsets;
    public final int totalGridSize;
    public final int[] candIdxFlat;
    public final double[] qFlat;
    public final double[] qLiquidFlat;
    public final double[] sigmaQLiquidFlat;
    public final double[][] wStarMatFlat;  // [totalGridSize][8]
    public final double[][] wfStarMatFlat; // [totalGridSize][8]
    public final double[] vStarFlat;
    public final boolean[] isSpiritFlat;
    public final boolean[] isMixerFlat;
    public final double[] nonSpiritBaseFactorFlat;

    private CatalogCache(
            List<String> names,
            Map<String, Integer> nameToIdx,
            double[] sigma,
            double[][] flavors,
            double[] intensity,
            double[] liquid,
            double[] medianMl,
            double[] q25Ml,
            double[] q75Ml,
            boolean[] isSpirit,
            boolean[] isMixer,
            double[][] compatMatrix,
            double[] rowMeans,
            double globalMean,
            int[] qMins,
            int[] qMaxs,
            int[] offsets,
            int totalGridSize,
            int[] candIdxFlat,
            double[] qFlat,
            double[] qLiquidFlat,
            double[] sigmaQLiquidFlat,
            double[][] wStarMatFlat,
            double[][] wfStarMatFlat,
            double[] vStarFlat,
            boolean[] isSpiritFlat,
            boolean[] isMixerFlat,
            double[] nonSpiritBaseFactorFlat
    ) {
        this.names = names;
        this.nameToIdx = nameToIdx;
        this.sigma = sigma;
        this.flavors = flavors;
        this.intensity = intensity;
        this.liquid = liquid;
        this.medianMl = medianMl;
        this.q25Ml = q25Ml;
        this.q75Ml = q75Ml;
        this.isSpirit = isSpirit;
        this.isMixer = isMixer;
        this.compatMatrix = compatMatrix;
        this.rowMeans = rowMeans;
        this.globalMean = globalMean;
        this.qMins = qMins;
        this.qMaxs = qMaxs;
        this.offsets = offsets;
        this.totalGridSize = totalGridSize;
        this.candIdxFlat = candIdxFlat;
        this.qFlat = qFlat;
        this.qLiquidFlat = qLiquidFlat;
        this.sigmaQLiquidFlat = sigmaQLiquidFlat;
        this.wStarMatFlat = wStarMatFlat;
        this.wfStarMatFlat = wfStarMatFlat;
        this.vStarFlat = vStarFlat;
        this.isSpiritFlat = isSpiritFlat;
        this.isMixerFlat = isMixerFlat;
        this.nonSpiritBaseFactorFlat = nonSpiritBaseFactorFlat;
    }

    /*
    Build a precomputed {CatalogCache} from an ordered ingredient list and the matrix.
    */
    public static CatalogCache fromIngredients(List<IngredientSpec> ingredients, double[][] compatMatrix) {
        Objects.requireNonNull(ingredients, "ingredients must not be null");
        Objects.requireNonNull(compatMatrix, "compatMatrix must not be null");
        int n = ingredients.size();
        if (compatMatrix.length != n) {
            throw new IllegalArgumentException(
                    "Compatibility matrix row count (" + compatMatrix.length + ") != ingredient count (" + n + ")");
        }

        List<String> names = new ArrayList<>(n);
        Map<String, Integer> nameToIdx = new HashMap<>(n * 2);
        double[] sigma = new double[n];
        double[][] flavors = new double[n][FLAVOR_COUNT];
        double[] intensity = new double[n];
        double[] liquid = new double[n];
        double[] medianMl = new double[n];
        double[] q25Ml = new double[n];
        double[] q75Ml = new double[n];
        boolean[] isSpirit = new boolean[n];
        boolean[] isMixer = new boolean[n];
        double[][] M = new double[n][n];

        for (int i = 0; i < n; i++) {
            IngredientSpec spec = Objects.requireNonNull(ingredients.get(i), "Ingredient at index " + i + " is null");
            if (nameToIdx.put(spec.name(), i) != null) {
                throw new IllegalArgumentException("Duplicate ingredient name in catalog: '" + spec.name() + "'");
            }
            names.add(spec.name());
            sigma[i] = spec.alcoholicStrength();
            double[] f = spec.flavors();
            System.arraycopy(f, 0, flavors[i], 0, FLAVOR_COUNT);
            intensity[i] = spec.intensity();
            liquid[i] = spec.liquid() ? 1.0 : 0.0;
            medianMl[i] = Math.max(spec.medianAmountMl(), 1e-6);
            q25Ml[i] = spec.q25Ml();
            q75Ml[i] = spec.q75Ml();

            isSpirit[i] = (sigma[i] >= SPIRIT_ABV_THRESHOLD) && (medianMl[i] >= SPIRIT_MIN_MEDIAN_ML);
            isMixer[i] = (sigma[i] == 0.0)
                    && (liquid[i] >= 0.5)
                    && (intensity[i] <= MIXER_MAX_INTENSITY)
                    && (medianMl[i] >= MIXER_MIN_MEDIAN_ML);

            if (compatMatrix[i] == null || compatMatrix[i].length != n) {
                throw new IllegalArgumentException("Compatibility matrix row " + i + " must have length " + n);
            }
            System.arraycopy(compatMatrix[i], 0, M[i], 0, n);
        }

        double[] rowMeans = new double[n];
        double globalMean;
        if (n <= 1) {
            for (int i = 0; i < n; i++) {
                rowMeans[i] = SINGLE_ING_COMPAT;
            }
            globalMean = SINGLE_ING_COMPAT;
        } else {
            double sumMeans = 0.0;
            for (int i = 0; i < n; i++) {
                double rowSum = 0.0;
                for (int j = 0; j < n; j++) {
                    if (j != i) {
                        rowSum += M[i][j];
                    }
                }
                rowMeans[i] = rowSum / (n - 1.0);
                sumMeans += rowMeans[i];
            }
            globalMean = sumMeans / n;
        }

        int[] qMins = new int[n];
        int[] qMaxs = new int[n];
        int[] offsets = new int[n + 1];
        for (int i = 0; i < n; i++) {
            int qMax = Math.max(1, (int) Math.floor(ALPHA * medianMl[i] + 1e-12));
            int qMin = Math.min(qMax, Math.max(MIN_AMOUNT_ML, (int) Math.rint(MIN_RATIO * medianMl[i])));
            qMaxs[i] = qMax;
            qMins[i] = qMin;
            offsets[i + 1] = offsets[i] + (qMax - qMin + 1);
        }

        int totalGrid = offsets[n];
        int[] candIdxFlat = new int[totalGrid];
        double[] qFlat = new double[totalGrid];
        double[] qLiquidFlat = new double[totalGrid];
        double[] sigmaQLiquidFlat = new double[totalGrid];
        double[][] wStarMatFlat = new double[totalGrid][FLAVOR_COUNT];
        double[][] wfStarMatFlat = new double[totalGrid][FLAVOR_COUNT];
        double[] vStarFlat = new double[totalGrid];
        boolean[] isSpiritFlat = new boolean[totalGrid];
        boolean[] isMixerFlat = new boolean[totalGrid];
        double[] nonSpiritBaseFactorFlat = new double[totalGrid];

        for (int i = 0; i < n; i++) {
            int pos = offsets[i];
            double med = medianMl[i];
            double qLow = q25Ml[i];
            double qHigh = q75Ml[i];
            double intens = intensity[i];
            double liq = liquid[i];
            double sig = sigma[i];
            boolean sp = isSpirit[i];
            boolean mx = isMixer[i];
            double inB = mx ? INNER_BETA_MIXER : INNER_BETA;
            double unB = mx ? UNDERSIZE_BETA_MIXER : UNDERSIZE_BETA;
            double ovB = mx ? OVERSIZE_BETA_MIXER : OVERSIZE_BETA;
            double rawCeil = ALPHA * med;

            for (int qInt = qMins[i]; qInt <= qMaxs[i]; qInt++, pos++) {
                double q = qInt;
                candIdxFlat[pos] = i;
                qFlat[pos] = q;
                double ql = q * liq;
                qLiquidFlat[pos] = ql;
                sigmaQLiquidFlat[pos] = sig * ql;

                DrinkEvaluator.fillPalateFlavorWeights(
                        q, intens, med, flavors[i], wStarMatFlat[pos], wfStarMatFlat[pos]);
                vStarFlat[pos] = DrinkEvaluator.compatVolumeWeight(q, intens, med, qLow);
                isSpiritFlat[pos] = sp;
                isMixerFlat[pos] = mx;
                nonSpiritBaseFactorFlat[pos] = DrinkEvaluator.pourRealismFactor(
                        q, med, qLow, qHigh, rawCeil, inB, unB, ovB);
            }
        }

        return new CatalogCache(
                Collections.unmodifiableList(names),
                Collections.unmodifiableMap(nameToIdx),
                sigma,
                flavors,
                intensity,
                liquid,
                medianMl,
                q25Ml,
                q75Ml,
                isSpirit,
                isMixer,
                M,
                rowMeans,
                globalMean,
                qMins,
                qMaxs,
                offsets,
                totalGrid,
                candIdxFlat,
                qFlat,
                qLiquidFlat,
                sigmaQLiquidFlat,
                wStarMatFlat,
                wfStarMatFlat,
                vStarFlat,
                isSpiritFlat,
                isMixerFlat,
                nonSpiritBaseFactorFlat
        );
    }

    /*
    Build a CatalogCache from sparse pairwise compatibility records (e.g. from PostgreSQL ingredient_pair}). 
    Any unstored off-diagonal pair defaults to 0.50;
    diagonal entries are always 0.0.
    */
    public static CatalogCache fromPairs(List<IngredientSpec> ingredients, List<PairCompatibility> pairs) {
        Objects.requireNonNull(ingredients, "ingredients must not be null");
        Objects.requireNonNull(pairs, "pairs must not be null");
        int n = ingredients.size();
        Map<String, Integer> indexMap = new HashMap<>(n * 2);
        for (int i = 0; i < n; i++) {
            indexMap.put(ingredients.get(i).name().strip(), i);
        }

        double[][] M = new double[n][n];
        for (int i = 0; i < n; i++) {
            for (int j = 0; j < n; j++) {
                M[i][j] = (i == j) ? 0.0 : SINGLE_ING_COMPAT;
            }
        }

        for (PairCompatibility pair : pairs) {
            Integer i = indexMap.get(pair.firstIngredient().strip());
            Integer j = indexMap.get(pair.secondIngredient().strip());
            if (i != null && j != null && !i.equals(j)) {
                M[i][j] = pair.compatibility();
                M[j][i] = pair.compatibility();
            }
        }

        return fromIngredients(ingredients, M);
    }

    /*
    Load {ingredients.csv} and {compatibility_matrix.csv} directly from disk.
    */
    public static CatalogCache fromCsv(Path ingredientsCsv, Path compatibilityMatrixCsv) throws IOException {
        List<IngredientSpec> ingredients = new ArrayList<>();
        try (BufferedReader br = Files.newBufferedReader(ingredientsCsv, StandardCharsets.UTF_8)) {
            String headerLine = br.readLine();
            if (headerLine == null) {
                throw new IllegalArgumentException("Empty ingredients CSV: " + ingredientsCsv);
            }
            List<String> headers = parseCsvLine(headerLine);
            Map<String, Integer> colIdx = new HashMap<>();
            for (int c = 0; c < headers.size(); c++) {
                colIdx.put(headers.get(c).strip(), c);
            }

            int nameCol = requireCol(colIdx, "name");
            int abvCol = requireCol(colIdx, "alcoholic_strength");
            int[] flvCols = new int[FLAVOR_COUNT];
            for (int k = 0; k < FLAVOR_COUNT; k++) {
                flvCols[k] = requireCol(colIdx, FLAVOR_COLS.get(k));
            }
            int intCol = requireCol(colIdx, "intensity");
            int liqCol = requireCol(colIdx, "liquid");
            int medCol = requireCol(colIdx, "median_amount_ml");
            int q25Col = requireCol(colIdx, "q25_ml");
            int q75Col = requireCol(colIdx, "q75_ml");

            String line;
            while ((line = br.readLine()) != null) {
                if (line.isBlank()) {
                    continue;
                }
                List<String> cells = parseCsvLine(line);
                String name = cells.get(nameCol).strip();
                double abv = Double.parseDouble(cells.get(abvCol).strip());
                double[] flv = new double[FLAVOR_COUNT];
                for (int k = 0; k < FLAVOR_COUNT; k++) {
                    flv[k] = Double.parseDouble(cells.get(flvCols[k]).strip());
                }
                double intens = Double.parseDouble(cells.get(intCol).strip());
                String rawLiq = cells.get(liqCol).strip().toLowerCase(Locale.ROOT);
                boolean isLiq = switch (rawLiq) {
                    case "true", "1", "1.0", "liquid" -> true;
                    case "false", "0", "0.0", "non_liquid" -> false;
                    default -> throw new IllegalArgumentException("Invalid liquid flag '" + rawLiq + "' for " + name);
                };
                double med = Double.parseDouble(cells.get(medCol).strip());
                double q25 = Double.parseDouble(cells.get(q25Col).strip());
                double q75 = Double.parseDouble(cells.get(q75Col).strip());

                ingredients.add(new IngredientSpec(name, abv, flv, intens, isLiq, med, q25, q75));
            }
        }

        int n = ingredients.size();
        double[][] rawMatrix = new double[n][n];

        try (BufferedReader br = Files.newBufferedReader(compatibilityMatrixCsv, StandardCharsets.UTF_8)) {
            String headerLine = br.readLine();
            if (headerLine == null) {
                throw new IllegalArgumentException("Empty compatibility matrix CSV: " + compatibilityMatrixCsv);
            }
            List<String> colHeaders = parseCsvLine(headerLine);
            Map<String, Integer> colNameToPos = new HashMap<>();
            for (int c = 1; c < colHeaders.size(); c++) {
                colNameToPos.put(colHeaders.get(c).strip(), c);
            }

            int[] csvColForIng = new int[n];
            for (int i = 0; i < n; i++) {
                String ingName = ingredients.get(i).name();
                Integer pos = colNameToPos.get(ingName);
                if (pos == null) {
                    throw new IllegalArgumentException("Ingredient '" + ingName + "' missing from matrix columns");
                }
                csvColForIng[i] = pos;
            }

            Map<String, List<String>> rowsByName = new HashMap<>(n * 2);
            String line;
            while ((line = br.readLine()) != null) {
                if (line.isBlank()) {
                    continue;
                }
                List<String> cells = parseCsvLine(line);
                rowsByName.put(cells.get(0).strip(), cells);
            }

            for (int i = 0; i < n; i++) {
                String rowName = ingredients.get(i).name();
                List<String> rowCells = rowsByName.get(rowName);
                if (rowCells == null) {
                    throw new IllegalArgumentException("Ingredient '" + rowName + "' missing from matrix rows");
                }
                for (int j = 0; j < n; j++) {
                    rawMatrix[i][j] = Double.parseDouble(rowCells.get(csvColForIng[j]).strip());
                }
            }
        }

        return fromIngredients(ingredients, rawMatrix);
    }

    private static int requireCol(Map<String, Integer> colIdx, String colName) {
        Integer idx = colIdx.get(colName);
        if (idx == null) {
            throw new IllegalArgumentException("Required CSV column missing: '" + colName + "'");
        }
        return idx;
    }

    static List<String> parseCsvLine(String line) {
        List<String> tokens = new ArrayList<>();
        StringBuilder sb = new StringBuilder();
        boolean inQuotes = false;
        for (int i = 0; i < line.length(); i++) {
            char ch = line.charAt(i);
            if (ch == '"') {
                if (inQuotes && i + 1 < line.length() && line.charAt(i + 1) == '"') {
                    sb.append('"');
                    i++;
                } else {
                    inQuotes = !inQuotes;
                }
            } else if (ch == ',' && !inQuotes) {
                tokens.add(sb.toString());
                sb.setLength(0);
            } else {
                sb.append(ch);
            }
        }
        tokens.add(sb.toString());
        return tokens;
    }
}
