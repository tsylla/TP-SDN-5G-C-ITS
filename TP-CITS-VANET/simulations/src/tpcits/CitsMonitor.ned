//
// TP C-ITS / VANET : moniteur global de la simulation.
//
// - Compte les trames transmises par les MAC 802.11p de tous les noeuds,
//   classées par nature (données V2I, perception V2V, contrôle de routage,
//   contrôle MAC), après la période de chauffe.
// - Journalise les réceptions de messages de perception (CSV) pour la fiche 04.
// - Journalise périodiquement la position de tous les noeuds (CSV).
//
package tpcits;

simple CitsMonitor
{
    parameters:
        @class(tpcits::CitsMonitor);
        @display("i=block/cogwheel");
        double warmup @unit(s) = default(100s);          // début de la fenêtre de mesure
        double positionInterval @unit(s) = default(1s);  // période du journal des positions (0 = désactivé)
        bool logPerception = default(true);              // journal des réceptions de perception
        string dataPrefix = default("CitsData");         // nom des paquets de données V2I
        string perceptionPrefix = default("CitsPerception"); // nom des paquets de perception V2V
        string outputPrefix;                             // préfixe des fichiers CSV produits
}
