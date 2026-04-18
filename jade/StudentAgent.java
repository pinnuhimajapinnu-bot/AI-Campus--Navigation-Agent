import jade.core.Agent;
import jade.core.AID;
import jade.core.behaviours.OneShotBehaviour;
import jade.lang.acl.ACLMessage;
import jade.lang.acl.MessageTemplate;

import org.json.JSONObject;
import org.json.JSONArray;

/**
 * StudentAgent (JADE)
 *
 * Represents a student on campus who needs navigation assistance.
 * This agent:
 *   1. Sends a route request to the NavigationAgent
 *   2. Receives the optimal route response
 *   3. Prints the step-by-step directions
 *
 * Usage:
 *   Pass arguments when launching: start;end;preference
 *   Example: java ... jade.Boot -gui student:StudentAgent(CB;LH;shortest)
 *
 *   Or defaults to CB → LH with shortest preference.
 *
 * Run both agents with JADE:
 *   java -cp jade.jar:json.jar:. jade.Boot -gui nav:NavigationAgent;student:StudentAgent(CB;LH)
 */
public class StudentAgent extends Agent {

    private String start      = "CB";
    private String end        = "LH";
    private String preference = "shortest";

    @Override
    protected void setup() {
        // Read arguments if provided
        Object[] args = getArguments();
        if (args != null && args.length >= 2) {
            start = args[0].toString().trim();
            end   = args[1].toString().trim();
            if (args.length >= 3) {
                preference = args[2].toString().trim();
            }
        }

        System.out.println("====================================");
        System.out.println("  StudentAgent started: " + getAID().getName());
        System.out.println("  Requesting route: " + start + " → " + end);
        System.out.println("  Preference: " + preference);
        System.out.println("====================================");

        addBehaviour(new OneShotBehaviour() {
            @Override
            public void action() {

                // ── Step 1: Send route request to NavigationAgent ──
                ACLMessage msg = new ACLMessage(ACLMessage.REQUEST);
                msg.addReceiver(new AID("nav", AID.ISLOCALNAME));
                String json = "{"
        + "\"start\":\"" + start + "\","
        + "\"end\":\"" + end + "\","
        + "\"preference\":\"" + preference + "\""
        + "}";

msg.setContent(json);
                msg.setConversationId("route-request-" + System.currentTimeMillis());

                System.out.println("\n[StudentAgent] Sending request to NavigationAgent...");
                send(msg);

                // ── Step 2: Wait for reply ──
                MessageTemplate mt = MessageTemplate.MatchPerformative(ACLMessage.INFORM);
                ACLMessage reply = blockingReceive(mt, 10000); // 10 second timeout

                if (reply == null) {
                    System.out.println("[StudentAgent] ERROR: No response received (timeout).");
                    return;
                }

                String jsonStr = reply.getContent();
                System.out.println("\n[StudentAgent] Raw response: " + jsonStr);

                // ── Step 3: Parse and display the route ──
                try {
                    printRoute(jsonStr);
                } catch (Exception e) {
                    System.out.println("[StudentAgent] Could not parse response: " + e.getMessage());
                    System.out.println("[StudentAgent] Raw: " + jsonStr);
                }
            }
        });
    }

    /**
     * Parse JSON response and print a human-readable route.
     */
    private void printRoute(String jsonStr) throws Exception {
        JSONObject json = new JSONObject(jsonStr);

        if (json.has("error")) {
            System.out.println("[StudentAgent] Navigation Error: " + json.getString("error"));
            return;
        }

        String fromLoc = json.getString("start");
        String toLoc   = json.getString("end");
        int    cost    = json.getInt("cost");
        int    hops    = json.getInt("hops");
        String strategy = json.getString("strategy");

        System.out.println("\n╔══════════════════════════════════════╗");
        System.out.println("  ROUTE: " + fromLoc + " → " + toLoc);
        System.out.println("  Strategy : " + strategy);
        System.out.println("  Total Cost: " + cost + " units (~" + cost + " min walk)");
        System.out.println("  Hops     : " + hops);
        System.out.println("╠══════════════════════════════════════╣");

        JSONArray steps = json.getJSONArray("steps");
        for (int i = 0; i < steps.length(); i++) {
            JSONObject step = steps.getJSONObject(i);
            String loc      = step.getString("location");
            String fullName = step.optString("fullName", loc);
            String type     = step.optString("type", "");

            if (i == 0) {
                System.out.printf("  [START] %-12s (%s)%n", loc, fullName);
            } else {
                int weight = step.optInt("edgeWeight", 0);
                System.out.printf("    ↓ walk %d units%n", weight);
                System.out.printf("  [%d]     %-12s (%s)%n", i, loc, fullName);
            }
        }

        System.out.println("╚══════════════════════════════════════╝\n");
    }

    @Override
    protected void takeDown() {
        System.out.println("[StudentAgent] Done. Shutting down.");
    }
}
