//
// TP C-ITS / VANET : moniteur global de la simulation (voir CitsMonitor.ned).
//

#ifndef TPCITS_CITSMONITOR_H
#define TPCITS_CITSMONITOR_H

#include <fstream>
#include <map>
#include <string>

#include "inet/common/INETDefs.h"

namespace tpcits {

using namespace omnetpp;

class CitsMonitor : public cSimpleModule, public cListener
{
  protected:
    enum Category { DATA, PERCEPTION, ROUTING, MAC_CONTROL, ARP, NUM_CATEGORIES };

    simsignal_t packetSentToLowerSignal = -1;
    simsignal_t packetReceivedSignal = -1;

    simtime_t warmup;
    simtime_t positionInterval;
    std::string dataPrefix;
    std::string perceptionPrefix;

    // compteurs de trames émises par les MAC (après la chauffe)
    long txCount[NUM_CATEGORIES] = {};
    long txBytes[NUM_CATEGORIES] = {};
    // détail des trames de routage par nom de paquet (contrôle et débogage)
    std::map<std::string, long> routingByName;

    long perceptionReceptions = 0;

    std::ofstream perceptionFile;
    std::ofstream positionFile;
    cMessage *positionTimer = nullptr;

  protected:
    virtual int numInitStages() const override { return 2; }
    virtual void initialize(int stage) override;
    virtual void handleMessage(cMessage *msg) override;
    virtual void finish() override;

    virtual void receiveSignal(cComponent *source, simsignal_t signalID, cObject *obj, cObject *details) override;

    Category classify(const char *name) const;
    static std::string baseName(const char *name);
    void logPositions();

  public:
    virtual ~CitsMonitor();
};

} // namespace tpcits

#endif
