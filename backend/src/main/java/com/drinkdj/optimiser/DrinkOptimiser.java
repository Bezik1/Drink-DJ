package com.drinkdj.optimiser;

import static com.drinkdj.optimiser.OptimiserConstants.ALPHA;
import static com.drinkdj.optimiser.OptimiserConstants.COMPAT_HARD_VETO_TAU;
import static com.drinkdj.optimiser.OptimiserConstants.COMPAT_HUB_DISCOUNT;
import static com.drinkdj.optimiser.OptimiserConstants.COMPAT_MIN_MIX;
import static com.drinkdj.optimiser.OptimiserConstants.COMPAT_TAU;
import static com.drinkdj.optimiser.OptimiserConstants.FLAVOR_COUNT;
import static com.drinkdj.optimiser.OptimiserConstants.INNER_BETA;
import static com.drinkdj.optimiser.OptimiserConstants.INNER_BETA_MIXER;
import static com.drinkdj.optimiser.OptimiserConstants.INNER_BETA_SPLIT;
import static com.drinkdj.optimiser.OptimiserConstants.LOOKAHEAD_BEAM_WIDTH;
import static com.drinkdj.optimiser.OptimiserConstants.LOOKAHEAD_COMPAT_BEAM;
import static com.drinkdj.optimiser.OptimiserConstants.LOOKAHEAD_WEIGHT;
import static com.drinkdj.optimiser.OptimiserConstants.MOCKTAIL_ABV_EPS;
import static com.drinkdj.optimiser.OptimiserConstants.OVERSIZE_BETA;
import static com.drinkdj.optimiser.OptimiserConstants.OVERSIZE_BETA_MIXER;
import static com.drinkdj.optimiser.OptimiserConstants.SINGLE_ING_COMPAT;
import static com.drinkdj.optimiser.OptimiserConstants.SPLIT_BASE_EXPONENT;
import static com.drinkdj.optimiser.OptimiserConstants.SPLIT_BASE_MED_EXPONENT;
import static com.drinkdj.optimiser.OptimiserConstants.UNDERSIZE_BETA;
import static com.drinkdj.optimiser.OptimiserConstants.UNDERSIZE_BETA_MIXER;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/*
Single-ingredient addition optimizer with strict zero-ABV mocktail filtering and
two-step beam lookahead for empty and single-ingredient base drinks
*/
public final class DrinkOptimiser {

    private DrinkOptimiser() {}

    /*
    Recommend the top ingredient topN additions for currentIngredients under preference
    */
    public static List<AdditionRecommendation> findBestAdditions(
        Map<String, Integer> currentIngredients,
        PreferenceProfile preference,
        CatalogCache cache,
        int topN
    ) {
        if (topN <= 0) {
            return List.of();
        }
        Map<String, Integer> cleanBase = DrinkEvaluator.validateInputs(currentIngredients, preference, cache);

        if (cleanBase.size() > 1) {
            return evaluateSingleStep(cleanBase, preference, cache, topN);
        }

        List<AdditionRecommendation> oneStep = evaluateSingleStep(cleanBase, preference, cache, null);
        if (oneStep.isEmpty()) {
            return List.of();
        }

        int utilBeamLimit = Math.min(LOOKAHEAD_BEAM_WIDTH, oneStep.size());
        List<Integer> beamIndices = new ArrayList<>(utilBeamLimit + LOOKAHEAD_COMPAT_BEAM);
        Set<Integer> seen = new HashSet<>((utilBeamLimit + LOOKAHEAD_COMPAT_BEAM) * 2);
        for (int i = 0; i < utilBeamLimit; i++) {
            beamIndices.add(i);
            seen.add(i);
        }

        record IndexedRec(int idx, AdditionRecommendation rec, double hubAdjCompat) {}
        List<IndexedRec> nonVetoed = new ArrayList<>();
        for (int i = 0; i < oneStep.size(); i++) {
            AdditionRecommendation rec = oneStep.get(i);
            if (rec.effectiveCompatibility() >= COMPAT_TAU && rec.minCompatibility() >= COMPAT_HARD_VETO_TAU) {
                int catIdx = cache.nameToIdx.get(rec.ingredient());
                double hubAdj = rec.marginalCompatibility() 
                    - COMPAT_HUB_DISCOUNT * Math.max(0.0, cache.rowMeans[catIdx] - cache.globalMean);
                nonVetoed.add(new IndexedRec(i, rec, hubAdj));
            }
        }
        nonVetoed.sort(
                Comparator.comparingDouble((IndexedRec ir) -> ir.hubAdjCompat()).reversed()
                .thenComparing(Comparator.comparingDouble((IndexedRec ir) -> ir.rec().effectiveCompatibility()).reversed())
                .thenComparing(Comparator.comparingDouble((IndexedRec ir) -> ir.rec().score()).reversed())
        );

        int compatLimit = Math.min(LOOKAHEAD_COMPAT_BEAM, nonVetoed.size());
        for (int k = 0; k < compatLimit; k++) {
            int idx = nonVetoed.get(k).idx();
            if (seen.add(idx)) {
                beamIndices.add(idx);
            }
        }

        List<AdditionRecommendation> rescored = new ArrayList<>(beamIndices.parallelStream().map(idx -> {
            AdditionRecommendation baseRec = oneStep.get(idx);
            String ingName = baseRec.ingredient();
            int ingIdx = cache.nameToIdx.get(ingName);
            int qMed = Math.min(
                baseRec.qMaxMl(),
                Math.max(baseRec.qMinMl(), (int) Math.rint(cache.medianMl[ingIdx]))
            );

            int[] candidatePours = (qMed != baseRec.optimalAmountMl())
                ? new int[]{baseRec.optimalAmountMl(), qMed}
                : new int[]{baseRec.optimalAmountMl()};

            double bestLaScore = Double.NEGATIVE_INFINITY;
            AdditionRecommendation bestRec = baseRec;

            for (int step1Amt : candidatePours) {
                Map<String, Integer> nextRecipe = new LinkedHashMap<>(cleanBase.size() + 1);
                nextRecipe.putAll(cleanBase);
                nextRecipe.put(ingName, step1Amt);

                double s1Score;
                double s1Compat;
                double s1CompatUtil;
                double s1Oversize;
                double s1Strength;

                if (step1Amt == baseRec.optimalAmountMl()) {
                    s1Score = baseRec.score();
                    s1Compat = baseRec.compatibility();
                    s1CompatUtil = baseRec.compatUtility();
                    s1Oversize = baseRec.oversizeFactor();
                    s1Strength = baseRec.resultingStrength();
                } else {
                    DrinkEvaluation ev = DrinkEvaluator.evaluateDrink(nextRecipe, preference, cache);
                    s1Score = ev.score();
                    s1Compat = ev.compatibility();
                    s1CompatUtil = ev.compatUtility();
                    s1Oversize = ev.oversizeFactor();
                    s1Strength = ev.strength();
                }

                List<AdditionRecommendation> step2 = evaluateSingleStep(nextRecipe, preference, cache, 1);
                double s2Score = step2.isEmpty() ? s1Score : step2.get(0).score();
                String s2Ing = step2.isEmpty() ? null : step2.get(0).ingredient();
                double laScore = (1.0 - LOOKAHEAD_WEIGHT) * s1Score + LOOKAHEAD_WEIGHT * s2Score;

                if (laScore > bestLaScore) {
                    bestLaScore = laScore;
                    bestRec = baseRec.withLookahead(
                            step1Amt,
                            s1Score,
                            s1Compat,
                            s1CompatUtil,
                            s1Oversize,
                            s1Strength,
                            s2Ing,
                            s2Score,
                            laScore
                    );
                }
            }

            return bestRec;
        }).toList());

        rescored.sort(Comparator.comparingDouble((AdditionRecommendation r) -> r.lookaheadScore()).reversed());

        List<AdditionRecommendation> combined = new ArrayList<>(Math.min(topN, oneStep.size()));
        for (AdditionRecommendation rec : rescored) {
            if (combined.size() >= topN) {
                return combined;
            }
            combined.add(rec);
        }
        for (int i = 0; i < oneStep.size() && combined.size() < topN; i++) {
            if (!seen.contains(i)) {
                combined.add(oneStep.get(i));
            }
        }
        return combined;
    }

    /*
    Call for all indgridients
    */
    public static List<AdditionRecommendation> findBestAdditions(
        Map<String, Integer> currentIngredients,
        PreferenceProfile preference,
        CatalogCache cache) {
    return findBestAdditions(currentIngredients, preference, cache, Integer.MAX_VALUE);
}

    /*
    Evaluate every feasible candidate s* across integer pours [qMin(s*), qMax(s*)]
    in a single flat pass over the precomputed candidate-pour grid.
    */
    static List<AdditionRecommendation> evaluateSingleStep(
            Map<String, Integer> currentIngredients,
            PreferenceProfile preference,
            CatalogCache cache,
            Integer topN
    ) {
        int nBase = currentIngredients.size();
        int nTotalNew = nBase + 1;
        int nCatalog = cache.names.size();

        double sigmaP = preference.alcoholicStrength();
        boolean mocktailMode = sigmaP <= MOCKTAIL_ABV_EPS;
        double[] fP = preference.flavors();
        double[] salience = DrinkEvaluator.flavorSalienceWeights(fP);

        boolean[] inBase = new boolean[nCatalog];
        int[] baseIdx = new int[nBase];
        double[] baseQ = new double[nBase];
        int bPos = 0;
        for (Map.Entry<String, Integer> entry : currentIngredients.entrySet()) {
            int idx = cache.nameToIdx.get(entry.getKey());
            inBase[idx] = true;
            baseIdx[bPos] = idx;
            baseQ[bPos] = entry.getValue();
            bPos++;
        }

        boolean anyValid = false;
        for (int i = 0; i < nCatalog; i++) {
            if (!inBase[i] && (!mocktailMode || cache.sigma[i] <= MOCKTAIL_ABV_EPS)) {
                anyValid = true;
                break;
            }
        }
        if (!anyValid) {
            return List.of();
        }

        int nBaseSpirits = 0;
        double vBaseSpirit = 0.0;
        double rBaseNonSpirit = 1.0;
        double lBase = 0.0;
        double sBase = 0.0;
        double nBasePairWeighted = 0.0;
        double dBasePairDenom = 0.0;
        double baseMinPair = Double.POSITIVE_INFINITY;
        double vBaseSum = 0.0;

        double[] wBaseVec = new double[FLAVOR_COUNT];
        double[] fBaseVec = new double[FLAVOR_COUNT];
        double[] baseQbar = new double[nBase];
        double[] baseQlow = new double[nBase];
        double[] baseQhigh = new double[nBase];
        boolean[] baseIsSpirit = new boolean[nBase];
        boolean[] baseIsMixer = new boolean[nBase];
        double[] baseV = new double[nBase];
        double[] baseVOther = new double[nBase];
        double[] baseMSum = new double[nBase];
        double[] baseMRowSum = new double[nBase];
        double[] baseMinOther = new double[nBase];
        double[] bAll = new double[nCatalog];
        double[] meanCompatAll = new double[nCatalog];
        double[] minCompatAll = new double[nCatalog];

        if (nBase > 0) {
            double[] tmpW = new double[FLAVOR_COUNT];
            double[] tmpWf = new double[FLAVOR_COUNT];
            for (int b = 0; b < nBase; b++) {
                int idx = baseIdx[b];
                double qb = baseQ[b];
                baseQbar[b] = cache.medianMl[idx];
                baseQlow[b] = cache.q25Ml[idx];
                baseQhigh[b] = cache.q75Ml[idx];
                baseIsSpirit[b] = cache.isSpirit[idx];
                baseIsMixer[b] = cache.isMixer[idx];

                if (baseIsSpirit[b]) {
                    nBaseSpirits++;
                    vBaseSpirit += qb;
                }

                DrinkEvaluator.fillPalateFlavorWeights(
                    qb, cache.intensity[idx], baseQbar[b], cache.flavors[idx], tmpW, tmpWf);
                for (int k = 0; k < FLAVOR_COUNT; k++) {
                    wBaseVec[k] += tmpW[k];
                    fBaseVec[k] += tmpWf[k];
                }

                baseV[b] = DrinkEvaluator.compatVolumeWeight(qb, cache.intensity[idx], baseQbar[b], baseQlow[b]);
                vBaseSum += baseV[b];

                double ql = qb * cache.liquid[idx];
                lBase += ql;
                sBase += cache.sigma[idx] * ql;
            }

            rBaseNonSpirit = DrinkEvaluator.drinkPourRealism(
                    baseQ, baseQbar, baseQlow, baseQhigh,
                    baseIsSpirit, baseIsMixer, nBaseSpirits, vBaseSpirit, nTotalNew
            );

            for (int b = 0; b < nBase; b++) {
                baseVOther[b] = vBaseSum - baseV[b];
                double mSum = 0.0;
                double rowSum = 0.0;
                double minOth = Double.POSITIVE_INFINITY;
                for (int b2 = 0; b2 < nBase; b2++) {
                    if (b == b2) {
                        continue;
                    }
                    double mVal = cache.compatMatrix[baseIdx[b]][baseIdx[b2]];
                    mSum += mVal * baseV[b2];
                    rowSum += mVal;
                    if (mVal < minOth) {
                        minOth = mVal;
                    }
                }
                baseMSum[b] = mSum;
                baseMRowSum[b] = rowSum;
                baseMinOther[b] = minOth;
            }

            if (nBase >= 2) {
                for (int i = 0; i < nBase; i++) {
                    for (int j = i + 1; j < nBase; j++) {
                        double mVal = cache.compatMatrix[baseIdx[i]][baseIdx[j]];
                        double vv = baseV[i] * baseV[j];
                        nBasePairWeighted += vv * mVal;
                        dBasePairDenom += vv;
                        if (mVal < baseMinPair) {
                            baseMinPair = mVal;
                        }
                    }
                }
            }

            for (int c = 0; c < nCatalog; c++) {
                double bDot = 0.0;
                double mSum = 0.0;
                double mMin = Double.POSITIVE_INFINITY;
                for (int b = 0; b < nBase; b++) {
                    double mVal = cache.compatMatrix[baseIdx[b]][c];
                    bDot += baseV[b] * mVal;
                    mSum += mVal;
                    if (mVal < mMin) {
                        mMin = mVal;
                    }
                }
                bAll[c] = bDot;
                meanCompatAll[c] = mSum / nBase;
                minCompatAll[c] = mMin;
            }
        }

        double[] cMargAll = new double[nCatalog];
        double[] cMinAll = new double[nCatalog];
        double[] cEffMargAll = new double[nCatalog];
        double[] gStarAll = new double[nCatalog];

        if (nBase == 0) {
            for (int c = 0; c < nCatalog; c++) {
                cMargAll[c] = SINGLE_ING_COMPAT;
                cMinAll[c] = SINGLE_ING_COMPAT;
                cEffMargAll[c] = SINGLE_ING_COMPAT;
            }
        } else {
            for (int c = 0; c < nCatalog; c++) {
                cMargAll[c] = vBaseSum > 0.0 ? (bAll[c] / vBaseSum) : meanCompatAll[c];
                cMinAll[c] = minCompatAll[c];
                cEffMargAll[c] = (1.0 - COMPAT_MIN_MIX) * cMargAll[c] + COMPAT_MIN_MIX * cMinAll[c];
                gStarAll[c] = DrinkEvaluator.asymmetricCompatScore(
                        cEffMargAll[c], cMinAll[c], cache.rowMeans[c], cache.globalMean);
            }
        }

        double hbW = DrinkEvaluator.highballWeight(nTotalNew);
        int nSpiritsIfSpirit = nBaseSpirits + 1;
        double[] fNew = new double[FLAVOR_COUNT];
        double[] mBcTmp = new double[nBase];
        double[] cbMinTmp = new double[nBase];
        double[] rowMeanTmp = new double[nBase];

        boolean singleBestOnly = (topN != null && topN == 1);
        List<AdditionRecommendation> results = singleBestOnly ? List.of() : new ArrayList<>(nCatalog);
        double bestSingleU = Double.NEGATIVE_INFINITY;
        int bestSingleIdx = -1;
        int bestSingleG = -1;
        double bestSingleCompatUtil = 0.0;
        double bestSingleRNew = 1.0;
        double bestSingleSigmaTilde = 0.0;

        for (int idx = 0; idx < nCatalog; idx++) {
            if (inBase[idx] || (mocktailMode && cache.sigma[idx] > MOCKTAIL_ABV_EPS)) {
                continue;
            }

            int s0 = cache.offsets[idx];
            int s1 = cache.offsets[idx + 1];
            double candMed = cache.medianMl[idx];
            double candQlow = cache.q25Ml[idx];
            double candQhigh = cache.q75Ml[idx];
            boolean candIsSpirit = cache.isSpirit[idx];
            boolean candIsMixer = cache.isMixer[idx];

            double spEffLow = 0.0;
            double spEffMed = 0.0;
            double spEffHigh = 0.0;
            double spInnerB = INNER_BETA;
            if (!mocktailMode && candIsSpirit) {
                if (nSpiritsIfSpirit >= 2) {
                    spEffMed = Math.max(1.0, candMed * Math.pow(nSpiritsIfSpirit, SPLIT_BASE_MED_EXPONENT));
                    spEffLow = Math.max(1.0, Math.min(candQlow * Math.pow(nSpiritsIfSpirit, SPLIT_BASE_EXPONENT), spEffMed));
                    spEffHigh = Math.max(spEffMed, candQhigh);
                    spInnerB = INNER_BETA_SPLIT;
                } else {
                    spEffLow = candQlow;
                    spEffMed = candMed;
                    spEffHigh = candQhigh;
                    spInnerB = INNER_BETA;
                }
            }

            double mxEffHigh = candQhigh;
            if (vBaseSpirit > 0.0 && hbW > 0.0 && candIsMixer) {
                mxEffHigh = DrinkEvaluator.highballUpperBound(candMed, candQhigh, vBaseSpirit, hbW);
            }

            double singleBaseGate = 1.0;
            if (nBase == 1) {
                double m0c = cache.compatMatrix[baseIdx[0]][idx];
                mBcTmp[0] = m0c;
                cbMinTmp[0] = m0c;
                rowMeanTmp[0] = cache.rowMeans[baseIdx[0]];
                singleBaseGate = DrinkEvaluator.compatibilityGate(
                        Math.min(m0c, cEffMargAll[idx]),
                        Math.min(baseMinPair, cMinAll[idx])
                );
            } else if (nBase > 1) {
                for (int b = 0; b < nBase; b++) {
                    double mBc = cache.compatMatrix[baseIdx[b]][idx];
                    mBcTmp[b] = mBc;
                    cbMinTmp[b] = Math.min(baseMinOther[b], mBc);
                    rowMeanTmp[b] = cache.rowMeans[baseIdx[b]];
                }
            }

            double bestU = Double.NEGATIVE_INFINITY;
            int bestG = s0;
            double bestCompatUtil = 0.0;
            double bestRNew = 1.0;
            double bestSigmaTilde = 0.0;

            for (int g = s0; g < s1; g++) {
                double q = cache.qFlat[g];

                // 1. Flavor & ABV alignment
                double[] wStar = cache.wStarMatFlat[g];
                double[] wfStar = cache.wfStarMatFlat[g];
                for (int k = 0; k < FLAVOR_COUNT; k++) {
                    double denW = wBaseVec[k] + wStar[k];
                    fNew[k] = denW > 0.0 ? (fBaseVec[k] + wfStar[k]) / denW : 0.0;
                }
                double denLiq = lBase + cache.qLiquidFlat[g];
                double sigmaTilde = denLiq > 0.0 ? (sBase + cache.sigmaQLiquidFlat[g]) / denLiq : 0.0;
                double sAlign = DrinkEvaluator.alignmentScore(sigmaP, fP, sigmaTilde, fNew, salience);

                // 2. Context-aware pour realism
                double rNew;
                if (!mocktailMode && candIsSpirit) {
                    double rBasePart = nBase > 0
                        ? DrinkEvaluator.drinkPourRealism(
                            baseQ, baseQbar, baseQlow, baseQhigh,
                            baseIsSpirit, baseIsMixer, nSpiritsIfSpirit, vBaseSpirit + q, nTotalNew)
                        : 1.0;
                    double rCandSp = DrinkEvaluator.pourRealismFactor(
                        q, spEffMed, spEffLow, spEffHigh, ALPHA * candMed,
                        spInnerB, UNDERSIZE_BETA, OVERSIZE_BETA);
                    rNew = rBasePart * rCandSp;
                } else {
                    double rCand = cache.nonSpiritBaseFactorFlat[g];
                    if (vBaseSpirit > 0.0 && hbW > 0.0 && candIsMixer) {
                        rCand = DrinkEvaluator.pourRealismFactor(
                            q, candMed, candQlow, mxEffHigh, ALPHA * candMed,
                            INNER_BETA_MIXER, UNDERSIZE_BETA_MIXER, OVERSIZE_BETA_MIXER);
                    }
                    rNew = rBaseNonSpirit * rCand;
                }

                // 3. Compatibility & clash gate
                double compatUtil;
                double gateNew;
                if (nBase == 0) {
                    compatUtil = 0.0;
                    gateNew = 1.0;
                } else {
                    double gv = cache.vStarFlat[g];
                    double minBaseCeff = Double.POSITIVE_INFINITY;
                    double vGbSum = 0.0;
                    double gbSum = 0.0;

                    for (int b = 0; b < nBase; b++) {
                        double mBc = mBcTmp[b];
                        double denMarg = baseVOther[b] + gv;
                        double cbMarg = denMarg > 0.0
                            ? (baseMSum[b] + mBc * gv) / denMarg
                            : ((baseMRowSum[b] + mBc) / nBase);
                        double cbMin = cbMinTmp[b];
                        double cbEff = (1.0 - COMPAT_MIN_MIX) * cbMarg + COMPAT_MIN_MIX * cbMin;
                        if (cbEff < minBaseCeff) {
                            minBaseCeff = cbEff;
                        }
                        double gb = DrinkEvaluator.asymmetricCompatScore(
                            cbEff, cbMin, rowMeanTmp[b], cache.globalMean);
                        vGbSum += baseV[b] * gb;
                        gbSum += gb;
                    }

                    double vNewSum = vBaseSum + gv;
                    compatUtil = vNewSum > 0.0
                        ? (vGbSum + gv * gStarAll[idx]) / vNewSum
                        : ((gbSum + gStarAll[idx]) / nTotalNew);
                    gateNew = (nBase == 1)
                        ? singleBaseGate
                        : DrinkEvaluator.compatibilityGate(
                            Math.min(minBaseCeff, cEffMargAll[idx]),
                            Math.min(baseMinPair, cMinAll[idx])
                        );
                }

                double u = DrinkEvaluator.compositeScore(rNew, gateNew, sAlign, compatUtil);
                if (u > bestU) {
                    bestU = u;
                    bestG = g;
                    bestCompatUtil = compatUtil;
                    bestRNew = rNew;
                    bestSigmaTilde = sigmaTilde;
                }
            }

            if (singleBestOnly) {
                if (bestU > bestSingleU) {
                    bestSingleU = bestU;
                    bestSingleIdx = idx;
                    bestSingleG = bestG;
                    bestSingleCompatUtil = bestCompatUtil;
                    bestSingleRNew = bestRNew;
                    bestSingleSigmaTilde = bestSigmaTilde;
                }
                continue;
            }

            double cDrink;
            if (nBase == 0) {
                cDrink = SINGLE_ING_COMPAT;
            } else {
                double vBest = cache.vStarFlat[bestG];
                double denom = dBasePairDenom + vBest * vBaseSum;
                cDrink = denom > 0.0
                    ? (nBasePairWeighted + vBest * bAll[idx]) / denom
                    : SINGLE_ING_COMPAT;
            }

            results.add(AdditionRecommendation.singleStep(
                cache.names.get(idx),
                (int) Math.round(cache.qFlat[bestG]),
                cache.qMins[idx],
                cache.qMaxs[idx],
                bestU,
                cDrink,
                cMargAll[idx],
                cMinAll[idx],
                cEffMargAll[idx],
                bestCompatUtil,
                bestRNew,
                bestSigmaTilde
            ));
        }

        if (singleBestOnly) {
            if (bestSingleIdx < 0) {
                return List.of();
            }
            double cDrink;
            if (nBase == 0) {
                cDrink = SINGLE_ING_COMPAT;
            } else {
                double vBest = cache.vStarFlat[bestSingleG];
                double denom = dBasePairDenom + vBest * vBaseSum;
                cDrink = denom > 0.0
                    ? (nBasePairWeighted + vBest * bAll[bestSingleIdx]) / denom
                    : SINGLE_ING_COMPAT;
            }
            return List.of(AdditionRecommendation.singleStep(
                cache.names.get(bestSingleIdx),
                (int) Math.round(cache.qFlat[bestSingleG]),
                cache.qMins[bestSingleIdx],
                cache.qMaxs[bestSingleIdx],
                bestSingleU,
                cDrink,
                cMargAll[bestSingleIdx],
                cMinAll[bestSingleIdx],
                cEffMargAll[bestSingleIdx],
                bestSingleCompatUtil,
                bestSingleRNew,
                bestSingleSigmaTilde
            ));
        }

        results.sort(Comparator.comparingDouble((AdditionRecommendation r) -> r.score()).reversed());
        if (topN != null && topN < results.size()) {
            return new ArrayList<>(results.subList(0, topN));
        }
        return results;
    }
}
