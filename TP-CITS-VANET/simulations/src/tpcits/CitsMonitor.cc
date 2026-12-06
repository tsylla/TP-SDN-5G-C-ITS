//
// TP C-ITS / VANET : moniteur global de la simulation (voir CitsMonitor.ned).
//

#include "CitsMonitor.h"

#include <cstring>
#include <filesystem>
#include <iomanip>

#include "inet/common/TimeTag_m.h"
#include "inet/common/packet/Packet.h"
#include "inet/mobility/contract/IMobility.h"

namespace tpcits {

Define_Module(CitsMonitor);

static bool startsWith(const char *s, const std::string& prefix)
{
    return s != nullptr && std::strncmp(s, prefix.c_str(), prefix.size()) == 0;
}

CitsMonitor::~CitsMonitor()
{
    cancelAndDelete(positionTimer);
}

void CitsMonitor::initialize(int stage)
{
    if (stage == 0) {
        warmup = par("warmup");
        positionInterval = par("positionInterval");
        dataPrefix = par("dataPrefix").stdstringValue();
        perceptionPrefix = par("perceptionPrefix").stdstringValue();

        packetSentToLowerSignal = registerSignal("packetSentToLower");
        packetReceivedSignal = registerSignal("packetReceived");

        // Les signaux remontent la hiérarchie : s'abonner au module racine
        // permet d'observer tous les noeuds, y compris ceux créés en cours de simulation.
        cModule *root = getSimulation()->getSystemModule();
        root->subscribe(packetSentToLowerSignal, this);

        std::string prefix = par("outputPrefix").stdstringValue();
        auto dir = std::filesystem::path(prefix).parent_path();
        if (!dir.empty())
            std::filesystem::create_directories(dir);
        if (par("logPerception").boolValue()) {
            root->subscribe(packetReceivedSignal, this);
            perceptionFile.open(prefix + "-perception.csv");
            if (!perceptionFile)
                throw cRuntimeError("Impossible de créer %s-perception.csv", prefix.c_str());
            perceptionFile << std::setprecision(10) << "t_rx;recepteur;emetteur;t_tx\n";
        }
        if (positionInterval > SIMTIME_ZERO) {
            positionFile.open(prefix + "-positions.csv");
            if (!positionFile)
                throw cRuntimeError("Impossible de créer %s-positions.csv", prefix.c_str());
            positionFile << std::setprecision(8) << "t;noeud;x;y;vitesse\n";
            positionTimer = new cMessage("positionTimer");
        }
    }
    else if (stage == 1) {
        if (positionTimer != nullptr)
            scheduleAt(warmup, positionTimer);
    }
}

void CitsMonitor::handleMessage(cMessage *msg)
{
    if (msg == positionTimer) {
        logPositions();
        scheduleAfter(positionInterval, positionTimer);
    }
    else
        throw cRuntimeError("Message inattendu : %s", msg->getName());
}

CitsMonitor::Category CitsMonitor::classify(const char *name) const
{
    if (startsWith(name, dataPrefix))
        return DATA;
    if (startsWith(name, perceptionPrefix))
        return PERCEPTION;
    static const char *macControl[] = {"WlanAck", "RTS", "CTS", "BasicBlockAck", "BlockAck", "Addba", "Delba", nullptr};
    for (int i = 0; macControl[i] != nullptr; i++)
        if (startsWith(name, macControl[i]))
            return MAC_CONTROL;
    if (startsWith(name, "arp"))
        return ARP;
    return ROUTING;
}

std::string CitsMonitor::baseName(const char *name)
{
    // "AODV-RREQ" -> "AODV-RREQ", "GPSRBeacon-12" -> "GPSRBeacon" : on retire un suffixe numérique éventuel
    std::string s = name != nullptr ? name : "";
    auto pos = s.find_last_of('-');
    if (pos != std::string::npos && pos + 1 < s.size() && s.find_first_not_of("0123456789", pos + 1) == std::string::npos)
        s.erase(pos);
    return s;
}

void CitsMonitor::receiveSignal(cComponent *source, simsignal_t signalID, cObject *obj, cObject *details)
{
    if (simTime() < warmup)
        return;
    auto packet = dynamic_cast<cPacket *>(obj);
    if (packet == nullptr)
        return;

    if (signalID == packetSentToLowerSignal) {
        // seules les émissions de la couche MAC 802.11 (wlan[*].mac) vers la radio nous intéressent
        cModule *parent = source->getParentModule();
        if (std::strcmp(source->getName(), "mac") != 0 || parent == nullptr || std::strcmp(parent->getName(), "wlan") != 0)
            return;
        Category c = classify(packet->getName());
        txCount[c]++;
        txBytes[c] += packet->getByteLength();
        if (c == ROUTING)
            routingByName[baseName(packet->getName())]++;
    }
    else if (signalID == packetReceivedSignal) {
        // réception d'un message de perception par une application
        if (!startsWith(packet->getName(), perceptionPrefix))
            return;
        // nom du paquet : "CitsPerception-<indice émetteur>-<numéro de séquence>"
        int sender = -1;
        const char *p = packet->getName() + perceptionPrefix.size();
        if (*p == '-')
            sender = atoi(p + 1);
        cModule *node = check_and_cast<cModule *>(source)->getParentModule();
        int receiver = (node != nullptr && std::strcmp(node->getName(), "node") == 0) ? node->getIndex() : -1;
        if (receiver == sender)
            return; // copie locale d'un envoi multicast (bouclage), pas une réception radio
        simtime_t sendTime = -1;
        if (auto inetPacket = dynamic_cast<inet::Packet *>(packet)) {
            for (auto& region : inetPacket->peekData()->getAllTags<inet::CreationTimeTag>())
                sendTime = region.getTag()->getCreationTime();
        }
        perceptionReceptions++;
        perceptionFile << simTime().dbl() << ";" << receiver << ";" << sender << ";" << sendTime.dbl() << "\n";
    }
}

void CitsMonitor::logPositions()
{
    double t = simTime().dbl();
    for (cModule::SubmoduleIterator it(getSimulation()->getSystemModule()); !it.end(); ++it) {
        cModule *mod = *it;
        bool isCar = std::strcmp(mod->getName(), "node") == 0;
        bool isRsu = std::strcmp(mod->getName(), "rsu") == 0;
        if (!isCar && !isRsu)
            continue;
        auto mobility = dynamic_cast<inet::IMobility *>(mod->getSubmodule("mobility"));
        if (mobility == nullptr)
            continue;
        inet::Coord pos = mobility->getCurrentPosition();
        double speed = mobility->getCurrentVelocity().length();
        positionFile << t << ";" << (isCar ? std::to_string(mod->getIndex()) : std::string("rsu")) << ";"
                     << pos.x << ";" << pos.y << ";" << speed << "\n";
    }
}

void CitsMonitor::finish()
{
    static const char *names[NUM_CATEGORIES] = {"Data", "Perception", "Routing", "MacControl", "Arp"};
    for (int c = 0; c < NUM_CATEGORIES; c++) {
        recordScalar((std::string("tx") + names[c] + ":count").c_str(), txCount[c]);
        recordScalar((std::string("tx") + names[c] + ":bytes").c_str(), txBytes[c]);
    }
    for (auto& entry : routingByName)
        recordScalar(("txRouting:" + entry.first).c_str(), entry.second);
    recordScalar("perceptionReceptions:count", perceptionReceptions);

    if (perceptionFile.is_open())
        perceptionFile.close();
    if (positionFile.is_open())
        positionFile.close();
}

} // namespace tpcits
