# raw-socket-icmp-ping-traceroute-tool
 A raw socket ICMP ping implementation traceroute tool

## Introduction
Traceroute is a computer networking diagnostic tool that allows a user to trace the route from a host running the traceroute program to any other host in the world. Traceroute is implemented with ICMP messages. It works by sending ICMP echo (ICMP type ‘8’) messages to the same destination with increasing time-to-live (TTL) field value. The routers along the traceroute path return ICMP Time Exceeded (ICMP type ‘11’ ) when the TTL field becomes zero. The final destination sends an ICMP reply (ICMP type ’0’ ) message on receiving the ICMP echo request. The IP addresses of the routers which send replies can be extracted from the received packets. The round-trip time between the sending host and a router is determined by setting a timer at the sending host.

For this project, you'll enhance your raw socket ICMP ping implementation to create a traceroute tool. The application will use ICMP messages to perform the traceroute, but for simplicity, it won’t strictly adhere to the official RFC 1739 specification.

## Instructions
Below you will find the skeleton code for the client. Your task is to modify and enhance this code to achieve the following goals:

Objectives:
* **Update the ```__validateIcmpReplyPacketWithOriginalPingData()``` function:**
    * Confirm the following items received are the same as what was sent:
        * sequence number
        * packet identifier
        * raw data
    * Set the valid data variable in the ```IcmpPacket_EchoReply``` class based on the outcome of the data comparison.
    * Create variables within the ```IcmpPacket_EchoReply``` class that identify whether each value that can be obtained from the class is valid. For example, the ```IcmpPacket_EchoReply``` class has an IcmpIdentifier. Create a variable, such as IcmpIdentifier_isValid, along with a getter function, such as ```getIcmpIdentifier_isValid()```, and a setting function, such as ```setIcmpIdentifier_isValid()```, so you can easily track and identify which data points within the echo reply are valid. Note: There are similar examples within the current skeleton code.
Create debug messages that show the expected and the actual values along with the comparison result.
* **Update the ```printResultToConsole()``` function:**
    * Identify if the echo response is valid and report the error information details. For example, if the raw data is different, print to the console what the expected value and the actual value.
    * Currently, the program calculates the round-trip time for each packet and prints it out individually. Modify the code to correspond to the way the standard ping program works. You will need to report the minimum, maximum, and average RTTs at the end of all pings from the client. In addition, calculate the packet loss rate (in percentage). It is recommended to create an output that is easily readable with the amount of data used for a trace route since a ping is the foundation for such functionality.
    * Your program can only detect timeouts and destination unreachable when receiving ICMP echo responses. Modify the Pinger program to parse the ICMP response error codes (type 0, 3, 11) and display the corresponding error results to the user in a human-readable form. Examples of ICMP response error codes are 0: Destination Network Unreachable, 1: Destination Host Unreachable. Ref: Internet Control Message Protocol (ICMP) Parameters.
    * Note: Although this requirement does not explicitly list which ICMP types and codes to implement, nor does it give a specific number to implement, it is easy to differentiate those that are currently valid and related from those that are not. It is recommended to use some kind of data structure to hold the types and codes so you can do a lookup instead of expanding the if/else structure currently in place.
* **Implement traceroute functionality:**
    * Use the traceRoute() function and update the __sendIcmpTraceRoute() function to handle sending ICMP echo requests with increasing TTL values and processing the responses to trace the route to the destination. 

## Additional Notes
* This lab requires the use of raw sockets. In some operating systems, you may need administrator/root privileges to be able to run your Traceroute program.
    * On Linux-based systems, your command will look something like this:
        * sudo python3 ICMPHelperLibrary.py
* See below for more information on the ICMP header.
* This will not work for websites that block ICMP traffic.
* You may have to turn your firewall or antivirus software off to allow the messages to be sent and received.
* After an initial run of 10 or so replies in a traceroute, you may start to get timeouts. Let the program run for a minute or so and then terminate with ctrl-c.
* You should use the ping and traceroute programs with your operating system to get more familiar with what to expect. Just note that we are not looking to replicate the output since our goal is to explore the ICMP protocol.

## ICMP Header
The ICMP header starts after bit 160 of the IP header (unless IP options are used).

| Bits |	160-167	| 168-175 |	176-183 |	184-191 |
|---|---|---|---|---|
|160	|Type|	Code	| Checksum | |	
|192| ID | ID |	Sequence |Sequence |

**Type**
ICMP type.
**Code**
Subtype to the given ICMP type.
**Checksum**
Error checking data calculated from the ICMP header + data, with value 0 for this field.
**ID**
An ID value, should be returned in the case of echo reply.
**Sequence**
A sequence value, should be returned in the case of echo reply.
### Echo Request
The echo request is an ICMP message whose data is expected to be received back in an echo reply ("pong"). The host must respond to all echo requests with an echo reply containing the exact data received in the request message.

* Type must be set to 8.
* Code must be set to 0.
* The Identifier and Sequence Number can be used by the client to match the reply with the request that caused the reply. In practice, most Linux systems use a unique identifier for every ping process, and sequence number is an increasing number within that process. Windows uses a fixed identifier, which varies between Windows versions, and a sequence number that is only reset at boot time.
* The data received by the echo request must be entirely included in the echo reply.
### Echo Reply
The echo reply is an ICMP message generated in response to an echo request and is mandatory for all hosts and routers.

* Type and code must be set to 0.
* The identifier and sequence number can be used by the client to determine which echo requests are associated with the echo replies.
* The data received in the echo request must be entirely included in the echo reply.
