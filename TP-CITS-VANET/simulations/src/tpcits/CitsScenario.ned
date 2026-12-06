//
// TP C-ITS / VANET : réseau de simulation Mérignac (Veins + INET).
//
// - les véhicules (node[*]) sont créés et détruits par le gestionnaire TraCI
//   au rythme de SUMO ; leur type dépend du protocole de routage (voir omnetpp.ini) ;
// - la RSU (rsu) est fixe, au carrefour central, et reçoit les flux V2I ;
// - le moniteur (monitor) compte les trames émises et journalise la perception.
//

package tpcits;

import inet.node.contract.INetworkNode;
import inet.node.inet.ManetRouter;
import inet.physicallayer.wireless.ieee80211.packetlevel.Ieee80211ScalarRadioMedium;
import inet.visualizer.common.IntegratedVisualizer;
import org.car2x.veins.subprojects.veins_inet.VeinsInetManager;
import org.car2x.veins.visualizer.roads.RoadsCanvasVisualizer;

network CitsScenario
{
    parameters:
        @display("bgb=1700,1700");
    submodules:
        radioMedium: Ieee80211ScalarRadioMedium {
            @display("p=60,60");
        }
        manager: VeinsInetManager {
            @display("p=60,140");
        }
        monitor: CitsMonitor {
            @display("p=60,220");
        }
        visualizer: IntegratedVisualizer {
            @display("p=60,300");
        }
        roadsCanvasVisualizer: RoadsCanvasVisualizer {
            @display("p=60,380");
        }
        rsu: <default("inet.node.inet.ManetRouter")> like INetworkNode {
            @display("i=device/antennatower");
        }
        node[0]: ManetRouter;
}
