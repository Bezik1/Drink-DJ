package com.drinkdj.optimiser;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;

import static com.drinkdj.optimiser.OptimiserConstants.*;

/*
Stateless mathematical evaluation primitives and full drink scoring function U(D, P).
*/
public final class DrinkEvaluator {

    private DrinkEvaluator() {}

    /*
    Validate current ingredients and preference profile against the loaded catalog.
    */
    public static Map<String, Integer> validateInputs(
            Map<String, Integer> currentIngredients,
            PreferenceProfile preference,
            CatalogCache cache
    ) {
        Objects.requireNonNull(currentIngredients, "currentIngredients must not be null");
        Objects.requireNonNull(preference, "preference must not be null");
        Objects.requireNonNull(cache, "cache must not be null");

        Map<String, Integer> cleaned = new LinkedHashMap<>(currentIngredients.size());
        for (Map.Entry<String, Integer> entry : currentIngredients.entrySet()) {
            String name = entry.getKey();
            Integer amount = entry.getValue();

            /*
            Suggest similar name if not found
            */
            if (name == null || !cache.nameToIdx.containsKey(name)) {
                List<String> matches = new ArrayList<>();
                if (name != null) {
                    String lower = name.toLowerCase(Locale.ROOT);
                    for (String candidate : cache.names) {
                        if (candidate.toLowerCase(Locale.ROOT).contains(lower)) {
                            matches.add(candidate);
                            if (matches.size() == 5) {
                                break;
                            }
                        }
                    }
                }
                String hint = matches.isEmpty() ? "" : " Did you mean one of: " + matches + "?";
                throw new IllegalArgumentException("Ingredient '" + name + "' not found in catalog." + hint);
            }

            if (amount == null || amount <= 0) {
                throw new IllegalArgumentException(
                    "Amount for '" + name + "' must be a positive integer (ml), got " + amount + ".");
            }
            cleaned.put(name, amount);
        }
        return cleaned;
    }

    /*
    Per-axis palate-weighted flavor weights w_{i,k} and weighted values w_{i,k} * f_{i,k}.
    */
    static void fillPalateFlavorWeights(
        double q,
        double intensity,
        double qBar,
        double[] flavors,
        double[] outW,
        double[] outWf
    ) {
        double safeQbar = Math.max(qBar, 1e-6);
        double wBase = Math.max(intensity, 0.0)
            * Math.pow(Math.max(safeQbar, FLAVOR_MEDIAN_FLOOR_ML), FLAVOR_MEDIAN_EXP)
            * Math.pow(Math.max(q / safeQbar, 1e-9), FLAVOR_RATIO_EXP);
        for (int k = 0; k < FLAVOR_COUNT; k++) {
            double wk = wBase * (1.0 + PALATE_BOOST[k] * (flavors[k] / 10.0));
            outW[k] = wk;
            outWf[k] = wk * flavors[k];
        }
    }

    /*
    Sublinear saturating presence weight v_i = iota_i * min(1, (q_i / q_{25,i})^{0.50}).
    */
    static double compatVolumeWeight(double q, double intensity, double qBar, double qLow) {
        double satAnchor = Math.max(1e-6, Math.min(qLow, Math.max(qBar, 1e-6)));
        double ratio = Math.max(0.0, q / satAnchor);
        return Math.max(intensity, 0.0) * Math.min(1.0, Math.pow(ratio, COMPAT_VOL_EXP));
    }

    /*
    Context-aware pour realism factor for a single ingredient.
    */
    static double pourRealismFactor(
            double q,
            double qBar,
            double qLow,
            double qHigh,
            double qCeil,
            double innerBeta,
            double undersizeBeta,
            double oversizeBeta
    ) {
        double safeQbar = Math.max(qBar, 1e-6);
        double safeLow = Math.max(1e-6, Math.min(qLow, safeQbar));
        double safeHigh = Math.max(safeQbar, qHigh);
        double ceilOnset = Math.max(safeHigh, CEILING_ONSET * qCeil);

        double logQ = Math.log(Math.max(q, 1e-9));
        double over = Math.max(0.0, logQ - Math.log(safeHigh));
        double under = Math.max(0.0, Math.log(safeLow) - logQ);
        double inner = logQ - Math.log(safeQbar);
        double ceilOver = Math.max(0.0, logQ - Math.log(ceilOnset));

        return Math.exp(
            -oversizeBeta * Math.pow(over, OVERSIZE_POWER)
                - undersizeBeta * (under * under)
                - innerBeta * (inner * inner)
                - CEILING_BETA * (ceilOver * ceilOver)
        );
    }

    static double highballWeight(int nTotal) {
        return Math.max(0.0, 1.0 - MIXER_HIGHBALL_TAPER_STEP * Math.max(0, nTotal - MIXER_HIGHBALL_MAX_INGS));
    }

    static double highballUpperBound(double qBar, double qHigh, double vSpirit, double hbWeight) {
        double hbTarget = Math.min(
            Math.min(MIXER_HIGHBALL_CAP_ML, MIXER_SPIRIT_MULT * Math.max(0.0, vSpirit)),
            MIXER_QMAX_FRAC * ALPHA * qBar
        );
        return Math.max(qBar, qHigh + hbWeight * Math.max(0.0, hbTarget - qHigh));
    }

    /*
    Drink-level pour realism R_D across all rows for a given spirit count, spirit volume, and drink size.
    */
    static double drinkPourRealism(
        double[] qVec,
        double[] qBar,
        double[] qLow,
        double[] qHigh,
        boolean[] isSpirit,
        boolean[] isMixer,
        int nSpirits,
        double vSpirit,
        int nTotal
    ) {
        double prod = 1.0;
        double hbW = highballWeight(nTotal);
        double spLowScale = nSpirits >= 2 ? Math.pow(nSpirits, SPLIT_BASE_EXPONENT) : 1.0;
        double spMedScale = nSpirits >= 2 ? Math.pow(nSpirits, SPLIT_BASE_MED_EXPONENT) : 1.0;

        for (int i = 0; i < qVec.length; i++) {
            double effLow = qLow[i];
            double effMed = qBar[i];
            double effHigh = qHigh[i];
            double inB = INNER_BETA;
            double unB = UNDERSIZE_BETA;
            double ovB = OVERSIZE_BETA;

            if (nSpirits >= 2 && isSpirit[i]) {
                effMed = Math.max(1.0, qBar[i] * spMedScale);
                effLow = Math.max(1.0, Math.min(qLow[i] * spLowScale, effMed));
                effHigh = Math.max(effMed, qHigh[i]);
                inB = INNER_BETA_SPLIT;
            }
            if (isMixer[i]) {
                if (hbW > 0.0) {
                    effHigh = highballUpperBound(qBar[i], effHigh, vSpirit, hbW);
                }
                inB = INNER_BETA_MIXER;
                unB = UNDERSIZE_BETA_MIXER;
                ovB = OVERSIZE_BETA_MIXER;
            }

            double rawCeil = ALPHA * Math.max(qBar[i], 1e-6);
            prod *= pourRealismFactor(qVec[i], effMed, effLow, effHigh, rawCeil, inB, unB, ovB);
        }
        return prod;
    }

    static double compatibilityGate(double cEff, double cMin) {
        double safeCeff = Math.max(0.0, cEff);
        double t1 = Math.min(1.0, safeCeff / COMPAT_HARD_VETO_TAU);
        double t2 = Math.min(1.0, safeCeff / COMPAT_TAU);
        double t3 = Math.min(1.0, Math.max(0.0, cMin) / COMPAT_HARD_VETO_TAU);
        return Math.pow(t1, COMPAT_GATE_POWER)
            * Math.pow(t2, COMPAT_SOFT_TAPER_POWER)
            * Math.pow(t3, COMPAT_MIN_POWER);
    }

    static double asymmetricCompatScore(double cEff, double cMin, double rowMean, double globalMean) {
        double cPos = cEff - COMPAT_HUB_DISCOUNT * Math.max(0.0, rowMean - globalMean);
        double posReward = COMPAT_POS_WEIGHT * Math.pow(Math.max(0.0, cPos - COMPAT_POS_TAU), COMPAT_POS_POWER);

        double rawRare = COMPAT_RARE_WEIGHT
            * Math.max(0.0, cEff - COMPAT_RARE_TAU)
            * Math.max(0.0, (cEff - rowMean) - COMPAT_RARE_LIFT_MIN)
            * Math.max(0.0, globalMean - rowMean);
        double rareBonus = COMPAT_RARE_CAP * Math.tanh(rawRare / COMPAT_RARE_CAP);

        double negPen = COMPAT_NEG_MAX * Math.tanh(Math.max(0.0, COMPAT_TAU - cEff) / COMPAT_NEG_SCALE)
            + COMPAT_PAIR_MAX * Math.tanh(Math.max(0.0, COMPAT_MIN_TAU - cMin) / COMPAT_PAIR_SCALE);
        return posReward + rareBonus - negPen;
    }

    static double[] flavorSalienceWeights(double[] fP) {
        double[] raw = new double[FLAVOR_COUNT];
        double sum = 0.0;
        for (int k = 0; k < FLAVOR_COUNT; k++) {
            double clamped = Math.max(0.0, Math.min(1.0, fP[k] / 10.0));
            raw[k] = 1.0 + FLAVOR_SALIENCE * Math.pow(clamped, FLAVOR_SALIENCE_POWER);
            sum += raw[k];
        }
        double scale = FLAVOR_COUNT / sum;
        for (int k = 0; k < FLAVOR_COUNT; k++) {
            raw[k] *= scale;
        }
        return raw;
    }

    static double alignmentScore(
        double sigmaP,
        double[] fP,
        double sigmaTilde,
        double[] fD,
        double[] salience
    ) {
        double dStr = (sigmaP - sigmaTilde) / ABV_SCALE;
        double phiStr = 100.0 / (1.0 + dStr * dStr);
        double flavorSum = 0.0;
        for (int k = 0; k < FLAVOR_COUNT; k++) {
            double df = (fP[k] - fD[k]) / FLAVOR_SCALE;
            double phiK = 100.0 / (1.0 + df * df);
            flavorSum += salience[k] * phiK;
        }
        return ABV_WEIGHT * phiStr + flavorSum;
    }

    static double compositeScore(double rD, double gate, double sAlign, double compatUtil) {
        return rD * (gate * sAlign + Math.max(0.0, compatUtil)) + Math.min(0.0, compatUtil);
    }

    /**
     * Compute composite score U(D, P) and component metrics for a single drink D.
     */
    public static DrinkEvaluation evaluateDrink(
            Map<String, Integer> recipe,
            PreferenceProfile preference,
            CatalogCache cache
    ) {
        Map<String, Integer> cleanRecipe = validateInputs(recipe, preference, cache);
        int n = cleanRecipe.size();
        if (n == 0) {
            return new DrinkEvaluation(
                0.0,
                SINGLE_ING_COMPAT,
                SINGLE_ING_COMPAT,
                SINGLE_ING_COMPAT,
                0.0,
                1.0,
                0.0,
                0,
                new double[FLAVOR_COUNT]
            );
        }

        int[] ingIdx = new int[n];
        double[] q = new double[n];
        double[] qBar = new double[n];
        double[] qLow = new double[n];
        double[] qHigh = new double[n];
        boolean[] isSpirit = new boolean[n];
        boolean[] isMixer = new boolean[n];

        int idxPos = 0;
        int totalAmountMl = 0;
        double totalLiquidMl = 0.0;
        double weightedAlcoholMl = 0.0;
        int nSpirits = 0;
        double vSpirit = 0.0;

        double[] sumW = new double[FLAVOR_COUNT];
        double[] sumWf = new double[FLAVOR_COUNT];
        double[] tmpW = new double[FLAVOR_COUNT];
        double[] tmpWf = new double[FLAVOR_COUNT];

        for (Map.Entry<String, Integer> entry : cleanRecipe.entrySet()) {
            int catIdx = cache.nameToIdx.get(entry.getKey());
            int amtInt = entry.getValue();
            double amt = amtInt;

            ingIdx[idxPos] = catIdx;
            q[idxPos] = amt;
            qBar[idxPos] = cache.medianMl[catIdx];
            qLow[idxPos] = cache.q25Ml[catIdx];
            qHigh[idxPos] = cache.q75Ml[catIdx];
            isSpirit[idxPos] = cache.isSpirit[catIdx];
            isMixer[idxPos] = cache.isMixer[catIdx];

            totalAmountMl += amtInt;
            double ql = amt * cache.liquid[catIdx];
            totalLiquidMl += ql;
            weightedAlcoholMl += cache.sigma[catIdx] * ql;

            if (cache.isSpirit[catIdx]) {
                nSpirits++;
                vSpirit += amt;
            }

            fillPalateFlavorWeights(amt, cache.intensity[catIdx], cache.medianMl[catIdx], cache.flavors[catIdx], tmpW, tmpWf);
            for (int k = 0; k < FLAVOR_COUNT; k++) {
                sumW[k] += tmpW[k];
                sumWf[k] += tmpWf[k];
            }
            idxPos++;
        }

        double sigmaTilde = totalLiquidMl > 0.0 ? weightedAlcoholMl / totalLiquidMl : 0.0;
        double[] fD = new double[FLAVOR_COUNT];
        for (int k = 0; k < FLAVOR_COUNT; k++) {
            fD[k] = sumW[k] > 0.0 ? sumWf[k] / sumW[k] : 0.0;
        }

        double rD = drinkPourRealism(q, qBar, qLow, qHigh, isSpirit, isMixer, nSpirits, vSpirit, n);

        double cDrink;
        double cMin;
        double cEff;
        double compatUtil;
        double gate;

        if (n == 1) {
            cDrink = SINGLE_ING_COMPAT;
            cMin = SINGLE_ING_COMPAT;
            cEff = SINGLE_ING_COMPAT;
            compatUtil = 0.0;
            gate = 1.0;
        } else {
            double[] v = new double[n];
            double vSum = 0.0;
            for (int i = 0; i < n; i++) {
                v[i] = compatVolumeWeight(q[i], cache.intensity[ingIdx[i]], qBar[i], qLow[i]);
                vSum += v[i];
            }

            double vvWeightedSum = 0.0;
            double vvSum = 0.0;
            double pairSum = 0.0;
            int pairCount = 0;
            cMin = Double.POSITIVE_INFINITY;

            for (int i = 0; i < n; i++) {
                for (int j = i + 1; j < n; j++) {
                    double mVal = cache.compatMatrix[ingIdx[i]][ingIdx[j]];
                    double vv = v[i] * v[j];
                    vvWeightedSum += vv * mVal;
                    vvSum += vv;
                    pairSum += mVal;
                    pairCount++;
                    if (mVal < cMin) {
                        cMin = mVal;
                    }
                }
            }

            cDrink = vvSum > 0.0 ? vvWeightedSum / vvSum : (pairSum / pairCount);
            cEff = (1.0 - COMPAT_MIN_MIX) * cDrink + COMPAT_MIN_MIX * cMin;

            double minCiEff = Double.POSITIVE_INFINITY;
            double vGiSum = 0.0;
            double giSum = 0.0;

            for (int i = 0; i < n; i++) {
                double mWeighted = 0.0;
                double mRowSum = 0.0;
                double ciMin = Double.POSITIVE_INFINITY;
                for (int j = 0; j < n; j++) {
                    if (i == j) {
                        continue;
                    }
                    double mVal = cache.compatMatrix[ingIdx[i]][ingIdx[j]];
                    mWeighted += v[j] * mVal;
                    mRowSum += mVal;
                    if (mVal < ciMin) {
                        ciMin = mVal;
                    }
                }
                double den = vSum - v[i];
                double ciMarg = den > 0.0 ? mWeighted / den : (mRowSum / (n - 1.0));
                double ciEff = (1.0 - COMPAT_MIN_MIX) * ciMarg + COMPAT_MIN_MIX * ciMin;
                if (ciEff < minCiEff) {
                    minCiEff = ciEff;
                }
                double gi = asymmetricCompatScore(
                    ciEff, ciMin, cache.rowMeans[ingIdx[i]], cache.globalMean);
                vGiSum += v[i] * gi;
                giSum += gi;
            }

            compatUtil = vSum > 0.0 ? vGiSum / vSum : (giSum / n);
            gate = compatibilityGate(minCiEff, cMin);
        }

        double[] fP = preference.flavors();
        double[] salience = flavorSalienceWeights(fP);
        double sAlign = alignmentScore(preference.alcoholicStrength(), fP, sigmaTilde, fD, salience);
        double u = compositeScore(rD, gate, sAlign, compatUtil);

        return new DrinkEvaluation(u, cDrink, cMin, cEff, compatUtil, rD, sigmaTilde, totalAmountMl, fD);
    }
}
