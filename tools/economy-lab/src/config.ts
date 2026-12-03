/**
 * Configuración del laboratorio. TODO valor numérico es TEST_ONLY.
 *
 * El perfil `baseline` no pretende describir Cuba ni una economía aprobada: es
 * un punto de partida documentado para comparar escenarios entre sí. Cada campo
 * económico enlaza con el parámetro del registro 44 que lo mantiene pendiente.
 */

export interface HouseholdConfig {
  /** Hogares sintéticos. Cada hogar representa un agente económico. */
  readonly households: number;
  /** Personas dependientes por hogar, para consumo y métricas per cápita. */
  readonly dependentsPerHousehold: number;
  /** Fracción de adultos en edad laboral, en puntos básicos. */
  readonly laborForceShareBp: number;
  /** Efectivo inicial por hogar, en centavos de CUP. */
  readonly initialCashCup: number;
  /** Fracción del ingreso disponible que se intenta ahorrar, en bp. */
  readonly savingsRateBp: number;
  /** Unidades de alimento por persona y día. */
  readonly foodUnitsPerPersonDay: number;
  /** Unidades de bienes no esenciales por persona y día. */
  readonly goodsUnitsPerPersonDay: number;
  /** Servicios por persona y día. */
  readonly servicesPerPersonDay: number;
  /** Viajes por trabajador y día. */
  readonly commutesPerWorkerDay: number;
  /** Hogares con acceso a NEM, en puntos básicos. */
  readonly premiumHouseholdsBp: number;
  /** NEM sintéticos iniciales por hogar premium (TEST_ONLY). */
  readonly premiumNemPerHousehold: number;
}

export interface FirmConfig {
  /** Empresas por región y sector. */
  readonly firmsPerRegionSector: number;
  /** Capital inicial por empresa, centavos CUP. */
  readonly initialCapitalCup: number;
  /** Inventario inicial de producto por empresa, unidades. */
  readonly initialInventoryUnits: number;
  /** Margen objetivo sobre coste unitario, en puntos básicos. */
  readonly targetMarginBp: number;
  /** Trabajadores máximos por empresa. */
  readonly maxWorkers: number;
  /** Salario privado diario por trabajador, centavos CUP. */
  readonly privateWageCupDay: number;
  /** Productividad base por trabajador y día, en unidades del sector. */
  readonly productivityUnitsPerWorkerDay: number;
  /** Coste de mantenimiento diario como fracción del capital, bp. */
  readonly maintenanceBpDay: number;
  /** Reacción de precio ante escasez (0..10000). */
  readonly priceAdjustmentBp: number;
  /** Variación máxima de precio por día, bp (guardia anti-espiral). */
  readonly maxDailyPriceChangeBp: number;
  /** Días de cobertura de inventario considerados normales. */
  readonly targetCoverageDays: number;
  /** Umbral de capital para declarar quiebra, centavos. */
  readonly insolvencyThresholdCup: number;
}

export interface MarketConfig {
  readonly foodPriceCup: number;
  readonly goodsPriceCup: number;
  readonly materialsPriceCup: number;
  readonly servicesPriceCup: number;
  readonly transportFareCup: number;
  readonly rentCupDay: number;
  readonly utilityBillCupDay: number;
  readonly bodegaBasketPriceCup: number;
  readonly bodegaBasketFoodUnits: number;
  readonly salesTaxBp: number;
  readonly payrollTaxBp: number;
  readonly profitTaxBp: number;
  /** Coste logístico por unidad y 100 km, centavos. */
  readonly freightCupPerUnit100km: number;
  /** Pérdida de mercancía por transporte, puntos básicos. */
  readonly transportLossBp: number;
  /** Multiplicador de precio por escasez regional, bp de elasticidad. */
  readonly scarcityElasticityBp: number;
}

export interface BankConfig {
  readonly reserveRequirementBp: number;
  readonly savingsInterestBpYear: number;
  readonly savingsInterestEnabled: boolean;
  readonly loansEnabled: boolean;
  readonly loanRateBpYear: number;
  readonly maxDebtToIncomeBp: number;
  readonly loanTermDays: number;
  readonly maxLoanCup: number;
  readonly liquidityBreakerBp: number;
}

export interface TreasuryConfig {
  readonly initialCashCup: number;
  readonly publicWageCupDay: number;
  readonly publicSectorShareBp: number;
  readonly procurementBudgetCupDay: number;
  readonly procurementPriceBpOfMarket: number;
  /** Fracción máxima del inventario de alimentos que compra el Estado, bp. */
  readonly procurementMaxShareBp: number;
  readonly transferBudgetCupDay: number;
}

export interface RemittanceConfig {
  readonly amountCup: number;
  readonly cycleMinutes: number;
  readonly windowMinutes: number;
  /** Presupuesto externo total del horizonte; al agotarse cesa la fuente. */
  readonly externalBudgetCup: number;
  /** Probabilidad de recogida dentro de la ventana, bp. */
  readonly claimProbabilityBp: number;
}

export interface ExchangeConfig {
  readonly nemToCuprRateCup: number;
  readonly spreadBp: number;
  readonly perCycleCapCupr: number;
  readonly enabled: boolean;
}

export interface EnergyConfig {
  readonly generationUnitsPerHousehold: number;
  readonly householdDemandUnits: number;
  readonly firmDemandUnitsPerWorker: number;
  readonly outageSeverityBp: number;
  readonly solarCoverageBp: number;
}

export interface CentralBankConfig {
  readonly maxIssueCupDay: number;
  readonly inflationBreakerBpYear: number;
  readonly reserveFloorBp: number;
}

export interface ShocksConfig {
  /** Día en que empieza cada choque; -1 lo desactiva. */
  readonly startDay: number;
  readonly durationDays: number;
  readonly transportCapacityBp: number;
  readonly energyGenerationBp: number;
  readonly inputCostBp: number;
  readonly demandBp: number;
  readonly layoffBp: number;
  readonly abandonmentBp: number;
  readonly hoardingBp: number;
  readonly populationGrowthBpPerMonth: number;
  readonly remittanceMultiplierBp: number;
  readonly rewardSpikeCupDay: number;
  readonly bankRunBp: number;
  readonly taxEvasionBp: number;
  readonly collusionMarkupBp: number;
  readonly employerFailure: boolean;
  readonly cupRLeakAttempt: boolean;
  readonly multiAccountClaim: boolean;
}

export interface LabConfig {
  readonly scenarioId: string;
  readonly seed: number;
  readonly startIso: string;
  readonly days: number;
  /** Minutos virtuales por tick. 1440 = un día. */
  readonly tickMinutes: number;
  readonly household: HouseholdConfig;
  readonly firm: FirmConfig;
  readonly market: MarketConfig;
  readonly bank: BankConfig;
  readonly treasury: TreasuryConfig;
  readonly remittance: RemittanceConfig;
  readonly exchange: ExchangeConfig;
  readonly energy: EnergyConfig;
  readonly centralBank: CentralBankConfig;
  readonly shocks: ShocksConfig;
  /** Hogares por encima de este umbral se contabilizan por lotes de región. */
}

export const NO_SHOCKS: ShocksConfig = {
  startDay: -1,
  durationDays: 0,
  transportCapacityBp: 10_000,
  energyGenerationBp: 10_000,
  inputCostBp: 10_000,
  demandBp: 10_000,
  layoffBp: 0,
  abandonmentBp: 0,
  hoardingBp: 0,
  populationGrowthBpPerMonth: 0,
  remittanceMultiplierBp: 10_000,
  rewardSpikeCupDay: 0,
  bankRunBp: 0,
  taxEvasionBp: 0,
  collusionMarkupBp: 0,
  employerFailure: false,
  cupRLeakAttempt: false,
  multiAccountClaim: false,
};

export const BASE_CONFIG: LabConfig = {
  scenarioId: 'baseline',
  seed: 20261203,
  startIso: '2026-12-03T00:00:00.000Z',
  days: 365,
  tickMinutes: 1440,
  household: {
    households: 5_000,
    dependentsPerHousehold: 2,
    laborForceShareBp: 5_500,
    initialCashCup: 80_000,
    savingsRateBp: 500,
    foodUnitsPerPersonDay: 3,
    goodsUnitsPerPersonDay: 0.3,
    servicesPerPersonDay: 0.2,
    commutesPerWorkerDay: 1,
    premiumHouseholdsBp: 500,
    premiumNemPerHousehold: 20,
  },
  firm: {
    firmsPerRegionSector: 1,
    initialCapitalCup: 5_000_000,
    initialInventoryUnits: 200,
    targetMarginBp: 2_000,
    maxWorkers: 100_000,
    privateWageCupDay: 10_000,
    productivityUnitsPerWorkerDay: 45,
    maintenanceBpDay: 5,
    priceAdjustmentBp: 2_500,
    maxDailyPriceChangeBp: 300,
    targetCoverageDays: 7,
    insolvencyThresholdCup: -500_000,
  },
  market: {
    foodPriceCup: 280,
    goodsPriceCup: 1_700,
    materialsPriceCup: 400,
    servicesPriceCup: 800,
    transportFareCup: 450,
    rentCupDay: 500,
    utilityBillCupDay: 300,
    bodegaBasketPriceCup: 5_000,
    bodegaBasketFoodUnits: 42,
    salesTaxBp: 0,
    payrollTaxBp: 0,
    profitTaxBp: 0,
    freightCupPerUnit100km: 300,
    transportLossBp: 100,
    scarcityElasticityBp: 5_000,
  },
  bank: {
    reserveRequirementBp: 1_000,
    savingsInterestBpYear: 0,
    savingsInterestEnabled: false,
    loansEnabled: false,
    loanRateBpYear: 1_800,
    maxDebtToIncomeBp: 3_000,
    loanTermDays: 180,
    maxLoanCup: 50_000,
    liquidityBreakerBp: 1_500,
  },
  treasury: {
    initialCashCup: 500_000_000,
    publicWageCupDay: 9_500,
    publicSectorShareBp: 1_500,
    procurementBudgetCupDay: 1_000_000,
    procurementPriceBpOfMarket: 10_000,
    procurementMaxShareBp: 3_000,
    transferBudgetCupDay: 0,
  },
  remittance: {
    amountCup: 300,
    cycleMinutes: 180,
    windowMinutes: 30,
    externalBudgetCup: 2_000_000_000,
    claimProbabilityBp: 3_000,
  },
  exchange: {
    nemToCuprRateCup: 10_000,
    spreadBp: 500,
    perCycleCapCupr: 500_000,
    enabled: true,
  },
  energy: {
    generationUnitsPerHousehold: 18,
    householdDemandUnits: 10,
    firmDemandUnitsPerWorker: 2,
    outageSeverityBp: 1_000,
    solarCoverageBp: 0,
  },
  centralBank: {
    maxIssueCupDay: 0,
    inflationBreakerBpYear: 2_500,
    reserveFloorBp: 1_000,
  },
  shocks: NO_SHOCKS,
};

type DeepPartial<T> = { [K in keyof T]?: T[K] extends object ? DeepPartial<T[K]> : T[K] };

export type ConfigOverride = DeepPartial<LabConfig>;

export function mergeConfig(base: LabConfig, override: ConfigOverride): LabConfig {
  return {
    ...base,
    ...override,
    household: { ...base.household, ...override.household },
    firm: { ...base.firm, ...override.firm },
    market: { ...base.market, ...override.market },
    bank: { ...base.bank, ...override.bank },
    treasury: { ...base.treasury, ...override.treasury },
    remittance: { ...base.remittance, ...override.remittance },
    exchange: { ...base.exchange, ...override.exchange },
    energy: { ...base.energy, ...override.energy },
    centralBank: { ...base.centralBank, ...override.centralBank },
    shocks: { ...base.shocks, ...override.shocks },
  };
}

/** Huella estable de la configuración para informes y reproducibilidad. */
export function configFingerprint(config: LabConfig): string {
  return JSON.stringify(config);
}

export function assertConfig(config: LabConfig): void {
  const problems: string[] = [];
  if (config.days <= 0) problems.push('days debe ser positivo');
  if (config.household.households <= 0) problems.push('households debe ser positivo');
  if (config.tickMinutes <= 0 || config.tickMinutes > 1440) problems.push('tickMinutes fuera de rango');
  if (config.remittance.windowMinutes > config.remittance.cycleMinutes) {
    problems.push('la ventana de remesa no puede superar el ciclo');
  }
  if (config.market.bodegaBasketPriceCup < 0) problems.push('precio de bodega inválido');
  if (config.exchange.nemToCuprRateCup < 0) problems.push('tasa de cambio inválida');
  if (config.household.premiumHouseholdsBp < 0 || config.household.premiumHouseholdsBp > 10_000) {
    problems.push('premiumHouseholdsBp fuera de rango');
  }
  if (config.bank.savingsInterestEnabled && config.bank.savingsInterestBpYear > 0) {
    problems.push('BANK-001 está DISABLED: el interés de ahorro no puede activarse');
  }
  if (problems.length > 0) throw new Error(`configuración inválida:\n- ${problems.join('\n- ')}`);
}
