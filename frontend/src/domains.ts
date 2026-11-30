// One pastel colour per job domain (class codes of docs/DATA_CONTRACT.md):
// the card colour tells the domain at a glance. Text stays black on all of them (contrast > 12:1).

export const DOMAIN_COLORS: Record<string, string> = {
  info_telecom: '#dcebfa',          // light blue
  commercial_vente: '#ffe1cf',      // peach
  industrie_production: '#e2e9df',  // sage grey
  elec_meca: '#fff1b8',             // light yellow
  finance_compta: '#d7f2e3',        // mint
  marketing_comm: '#fbd9ec',        // pink
  admin_secretariat: '#e8e1fb',     // lavender
  service_client: '#d3f1f4',        // light cyan
  logistique_transport: '#f6e3d3',  // sand
  btp_immobilier: '#e9edcf',        // light olive
  sante_pharma: '#cff0e6',          // aqua mint
  hotellerie_tourisme: '#ffdcdc',   // rose
  enseignement_formation: '#dde3ff',// periwinkle
  rh: '#f3ddf7',                    // orchid
  autre: '#eeeeec',                 // neutral
}

export function domainColor(code: string | null | undefined): string {
  return (code && DOMAIN_COLORS[code]) || DOMAIN_COLORS.autre
}
