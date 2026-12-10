'use strict';
/* Testomgeving: alle omgevingsafhankelijke waarden staan uitsluitend hier. */
window.OWZ_CONFIG=Object.freeze({
  environment:'test',
  version:'1.16a-test',
  supabase:Object.freeze({
    url:'https://lemcbncvqcsffatsxpdq.supabase.co',
    anonKey:'sb_publishable_xvnpAGVE1Kf3DhO0PDck7g_ck1nix2O',
    adminAnonKey:'sb_publishable_Lo6PkEOT4z5GgLRgkDrx4Q_5O0Y0PsB'
  }),
  storage:Object.freeze({
    favoritesKey:'owz_test_favorites',
    favoriteRecoveryCodeKey:'owz_test_favorite_recovery_code',
    releaseWelcomeSeenKey:'owz_test_release_welcome_seen',
    releaseWelcomeNeverKey:'owz_test_release_welcome_never',
    regulationUpdatesSeenKey:'owz_test_regulation_updates_seen'
  }),
  regulations:Object.freeze([
    {id:'OW',name:'Omgevingswet',bwb:'BWBR0037885',file:'ow_legal_graph.json'},
    {id:'BAL',name:'Besluit activiteiten leefomgeving (BAL)',bwb:'BWBR0041330',file:'bal_legal_graph.json'},
    {id:'BBL',name:'Besluit bouwwerken leefomgeving (BBL)',bwb:'BWBR0041297',file:'bbl_legal_graph.json'},
    {id:'BKL',name:'Besluit kwaliteit leefomgeving (BKL)',bwb:'BWBR0041313',file:'bkl_legal_graph.json'},
    {id:'OB',name:'Omgevingsbesluit (OB)',bwb:'BWBR0041278',file:'ob_legal_graph.json'},
    {id:'OR',name:'Omgevingsregeling (OR)',bwb:'BWBR0045528',file:'or_legal_graph.json'},
    {id:'IWO',name:'Invoeringswet Omgevingswet (IWO)',bwb:'BWBR0043660',file:'iwo_legal_graph.json'},
    {id:'IBO',name:'Invoeringsbesluit Omgevingswet (IBO)',bwb:'BWBR0044923',file:'ibo_legal_graph.json'},
    {id:'IRO',name:'Invoeringsregeling Omgevingswet (IRO)',bwb:'BWBR0044722',file:'iro_legal_graph.json'},
    {id:'BBK',name:'Besluit bodemkwaliteit (Bbk)',bwb:'BWBR0022929',file:'bbk_legal_graph.json'},
    {id:'RBK',name:'Regeling bodemkwaliteit 2022 (Rbk 2022)',bwb:'BWBR0047808',file:'rbk_legal_graph.json'},
    {id:'RBRG',name:'Regeling beoordeling reinigbaarheid grond (Rbrg)',bwb:'BWBR0020104',file:'rbrg_legal_graph.json'}
  ])
});
