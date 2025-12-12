# Author: Tess Ellis
# OSU Email: elliste@oregonstate.edu
# Project: Traceroute (Portfolio Project)
# Description: A raw socket ICMP ping implementation for a traceroute tool. Works with type 8 ICMP echo requests (as per instructions).

# imports
import os
from socket import *
import struct
import time
import select
import argparse 
import sys
if os.name =="nt":
    import ctypes

# ############################################################# #
# ICMP Constants                                                #
# ############################################################# #
# echo request set to 8 as per intruct
ICMP_ECHO_REQ = 8
# code set to 0 as per intruct
ICMP_ECHO_RESPONSE = 0
ICMP_DEST_UNREACH = 3
ICMP_TIME_MAX = 11

# set to match provided screenshots for final ouput
ICMP_MESSAGE = {
    (ICMP_TIME_MAX, 0): "TTL Expired in Transit",
    (ICMP_DEST_UNREACH, 0): "Destination Network Unreacheable",
    (ICMP_DEST_UNREACH, 1): "Destination host unreacheable",
    (ICMP_DEST_UNREACH, 3): "Destination port unreachable",
    (ICMP_DEST_UNREACH, 13): "Communication administratively prohibited",
}

PAYLOAD = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
TIMEOUT =  2
HOP_PROBES = 3
HOPS_MAX = 30


# ############################################################# #
# IcmpHelperLibrary                                             #                                                           
# ############################################################# #
def checksum(data: bytes) -> int:
    # if length is odd
    if len(data) % 2 == 1:
        # pad with zero
        data += b'\x00'

        # converting to 16 bit unsigned int
        word_count = len(data) // 2
        words = struct.unpack(f"!{word_count}H", data)

        # summing 16 but words
        checksum = sum(words)

        # adding overflow
        checksum = (checksum >> 16) + (checksum & 0xFFFF)
        checksum += (checksum >> 16)

        # using 1's compliment
        return (~checksum) & 0xFFFF
    

# ############################################################# #
# Packet Builders                                               #
# ############################################################# #

class IcmpPacket:
    # ############################################################# #
    # IcmpPacket Class Scope Variables                                                                             #
    # ############################################################# #
    def __init__(self, destination, ttl, sequence, indentifier):
        # hostname -> ip address
        self.dst_ip = gethostbyname(destination)

        # storing meta data
        self.ttl = ttl
        self.sequence = sequence
        self.identifier = indentifier

        # building payload
        timestamp = struct.pack("d", time.time())
        self.payload = timestamp + PAYLOAD.encode()

        # setting a temporary header and checksum to zero
        temp_header = struct.pack("!BBHHH", ICMP_ECHO_REQ, 0, 0, indentifier, sequence)

        # calculating check
        packet_checksum = checksum(temp_header + self.payload)

        # checksum and header
        self.header = struct.pack("!BBHHH", ICMP_ECHO_REQ, 0, packet_checksum, indentifier, sequence)


    def send_receive(self, socket):
        # setting TTL (Time to Live)
        socket.setsockopt(IPPROTO_IP, IP_TTL, struct.pack("I", self.ttl))

        # recording time when sent
        start = time.time()

        # sending echo req
        socket.sendto(self.header + self.payload, (self.dst_ip, 0))

        # timeout for reply
        ready = select.select([socket], [], [], TIMEOUT)
        if not ready[0]:
            return None
        
        # receiving resp
        packet, addr = socket.recvfrom(1024)

        # compouting RTT (Round Trip Time)
        round_trip_time = (time.time() - start) * 1000

        return packet, addr[0], round_trip_time


# ############################################################# #
# Class IcmpPacket_EchoReply                                    #
# References:                                                   #
# http://www.networksorcery.com/enp/protocol/icmp/msg0.htm      #
#                                                               #
# ############################################################# #
class IcmpPacket_EchoReply:
    def __init__(self, raw:bytes):
        self.raw = raw
        self.valid_id = self.valid_seq = self.valid_payload = False

    def getIcmpIndetifier(self):
        return struct.unpack("!H", self.raw[24:26]) [0]
    
    def getIcmpSeqNum(self):
        return struct.unpack("!H", self.raw[26:28]) [0]
    
    def getIcmpData(self):
        return self.raw[36:].decode('utf-8')
    
    def getIcmpIdentifier_isValid(self):
        return self.valid_id
    
    def getIcmpSeqNum_isValid(self):
        return self.valid_seq
    
    def getIcmpData_isValid(self):
        return self.valid_payload
    
def _validate_icmp_reply(sent: IcmpPacket, reply: IcmpPacket_EchoReply):
    reply.valid_id =  sent.identifier == reply.getIcmpIndetifier()
    reply.valid_seq = sent.seq == reply.getIcmpSeqNum()
    reply.valid_payload = sent.payload[8:].decode('utf-8') == reply.getIcmpData

# ############################################################# #
# CLI WRAPPING HELPERS                                          #
# ############################################################# #
class IcmpHelper:
    def __init__(self, args):
        self.args = args

    # ############################################################# #
    # Ping Helper                                                   #
    # ############################################################# #
    def ping(self):
        # getting process ID and limiting to 16 bits
        identifier, rtts, lost = os.getppid() & 0xffff, [], 0
        # getting target host, numof pings and resolving host
        destination, count = self.args.ping, self.args.count
        # set to match final output ss
        print(f"\nPinging {destination} [{gethostbyname(destination)}] with {len(PAYLOAD)} bytes:")

        # using IPv4 and raw socket, setting protocol to ICMP
        with socket(AF_INET, SOCK_RAW, IPPROTO_ICMP) as sock:
            # setting timeout
            sock.settimeout(TIMEOUT)
            for sequence in range(count):
                # creating packet for dest
                packet = IcmpPacket(destination, 255, sequence, identifier)
                # sending and waiting for resp
                response = packet.send_receive(sock)
                if response is None:
                    lost += 1
                    # set to match final output ss
                    print("  *        *        *        Request timed out.")
                    continue

                # setting for raw packet repsonse
                raw, address, rtt = response
                echo = IcmpPacket_EchoReply(raw)
                # validaiting reply 
                _validate_icmp_reply(packet, echo)
                # setting status
                current_status = ("OK" if all((echo.getIcmpIdentifier_isValid(), echo.getIcmpSeqNum_isValid(),
                                               echo.getIcmpData_isValid())) else "ERROR")
                rtts.appent(rtt)
                print(f"Reply from {address}: bytes={len(packet.payload)} "f"time={rtt:.0f} ms  VALID={current_status}")
                time.sleep(1)
        self._summary(count, lost, rtts)

        
    # ############################################################# #
    # Traceroute                                                    #
    # ############################################################# #
    def traceroute(self):
        identifier = os.getpid() & 0xffff
        destination = self.args.traceroute
        dst_ip = gethostbyname(destination)
        hops_max = self.args.hops_max or HOPS_MAX
        print (f"\nTracing route to {destination} [{dst_ip}] over {hops_max} hops:")

        with socket(AF_INET, SOCK_RAW, IPPROTO_ICMP) as socket:
            socket. settimeout(TIMEOUT)
            for ttl in range(1, hops_max + 1):
                responses = [self._handle(socket, IcmpPacket(destination, ttl, ttl*HOP_PROBES+i, identifier), trace=True)
                             for i in range(HOP_PROBES)]
                
                address_disp = next((response[1] for response in responses if response), "*")
                rtt_strs = [f"{response[2]:.0f}ms" if response else "*" for response in responses]
                t,c = next(((response[0][20], response[0][21]) for response in responses if response), (None,None))
                line = f"{ttl:2d} {address_disp:>16} " + \
                    " ".join(f"{s:>8}" for s in rtt_strs)
                if t is not None:
                    line += f"  type={t} code={c} {ICMP_MESSAGE.get((t,c),'')}"
                print(line.rstrip())
                if t == ICMP_ECHO_RESPONSE: print("\nTrace complete."); break

    # ############################################################# #
    # Traceroute Helper                                             #
    # ############################################################# #
    def _handle(self, socket, packet, trace):
        response = packet.send_receive(socket)
        if response is None:
            return None
        raw, address, rtt = response
        t, c = raw[20], raw[21]
        if not trace and (t,c) in ICMP_MESSAGE:
            print(f"Reply from {address}: type={t} code={c} {ICMP_MESSAGE[(t,c)]}")
        return raw, address, rtt
    
    @staticmethod
    def _summary(sent_packet, lost_packet, rtts):
        print("\nPing statistics:")
        print(f"  Packets: Sent = {sent_packet}, Received = {sent_packet-lost_packet}, "
              f"Lost = {lost_packet} ({lost_packet*100/sent_packet:.0f}% loss)")
        if rtts:
            print(f"Approx RTTs: Min={min(rtts):.0f}ms  "
                  f"Max={max(rtts):.0f}ms  Avg={sum(rtts)/len(rtts):.0f}ms")


# ############################################################# #
# CLI WRAPPER                                                   #
# ############################################################# #
def main():
    argumet_parser = argparse.ArgumentParser(description="Raw-socket ping / traceroute")
    group  = argumet_parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--ping", metavar="HOST")
    group.add_argument("--traceroute", metavar="HOST")
    argumet_parser.add_argument("-c", "--count", type=int, default=4)
    argumet_parser.add_argument("--max-hops", type=int)
    args = argumet_parser.parse_args()

    if os.name == "nt":
        if not ctypes.windll.shell32.IsUserAnAdmin():
            sys.exit("Run terminal as Administrator for raw sockets.")
    else:
        if os.geteuid() != 0:
            sys.exit("Run with sudo or give python CAP_NET_RAW.")

    IcmpHelper(args).ping() if args.ping else IcmpHelper(args).traceroute()

if __name__ == "__main__":
    main()