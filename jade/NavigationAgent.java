import jade.core.Agent;
import jade.core.behaviours.CyclicBehaviour;
import jade.lang.acl.ACLMessage;
import org.json.JSONObject;
import java.net.*;
import java.io.*;

public class NavigationAgent extends Agent {

    private static final String FLASK_BASE_URL = "http://127.0.0.1:5000";

    @Override
    protected void setup() {
        // 🔥 ADD THIS BLOCK HERE
new Thread(() -> {
    try {
        ServerSocket server = new ServerSocket(6000);
        System.out.println("🌐 JADE Socket Server running on port 6000...");

        while (true) {
            Socket client = server.accept();

            BufferedReader in = new BufferedReader(
                    new InputStreamReader(client.getInputStream()));
            PrintWriter out = new PrintWriter(client.getOutputStream(), true);

            String input = in.readLine();
            System.out.println("[JADE] Received from frontend: " + input);

            JSONObject obj = new JSONObject(input);

            String start = obj.getString("start");
            String end = obj.getString("end");
            String preference = obj.optString("preference", "shortest");

            String apiUrl = FLASK_BASE_URL + "/internal_route?start=" +
                    URLEncoder.encode(start, "UTF-8") +
                    "&end=" + URLEncoder.encode(end, "UTF-8") +
                    "&preference=" + URLEncoder.encode(preference, "UTF-8");

            String result = httpGet(apiUrl);

            out.println(result);
            client.close();
        }

    } catch (Exception e) {
        System.out.println("Socket error: " + e.getMessage());
    }
}).start();
        System.out.println("====================================");
        System.out.println("  NavigationAgent started: " + getAID().getName());
        System.out.println("  Listening for route requests...");
        System.out.println("====================================");

        addBehaviour(new CyclicBehaviour() {
            @Override
            public void action() {

                ACLMessage msg = receive();

                if (msg != null) {

                    String content = msg.getContent().trim();
                    System.out.println("\n[NavigationAgent] Received request: " + content);

                    try {
                        // ✔ JSON parsing ONLY
                        JSONObject obj = new JSONObject(content);

                        String start = obj.getString("start");
                        String end = obj.getString("end");
                        String preference = obj.optString("preference", "shortest");

                        // Call Flask API
                        String apiUrl = FLASK_BASE_URL + "/internal_route?start=" +
                                URLEncoder.encode(start, "UTF-8") +
                                "&end=" + URLEncoder.encode(end, "UTF-8") +
                                "&preference=" + URLEncoder.encode(preference, "UTF-8");

                        String response = httpGet(apiUrl);

                        System.out.println("[NavigationAgent] Route result: " + response);

                        sendReply(msg, response);

                    } catch (Exception e) {
                        System.err.println("[NavigationAgent] Error: " + e.getMessage());
                        sendReply(msg, "{\"error\": \"" + e.getMessage() + "\"}");
                    }

                } else {
                    block();
                }
            }
        });
    }

    // ─── HTTP CALL ─────────────────────────────
    private String httpGet(String urlStr) throws IOException {
        URL url = new URL(urlStr);
        HttpURLConnection conn = (HttpURLConnection) url.openConnection();
        conn.setRequestMethod("GET");

        BufferedReader br = new BufferedReader(
                new InputStreamReader(conn.getInputStream())
        );

        StringBuilder response = new StringBuilder();
        String line;

        while ((line = br.readLine()) != null) {
            response.append(line);
        }

        br.close();
        return response.toString();
    }

    // ─── SEND REPLY ─────────────────────────────
    private void sendReply(ACLMessage original, String content) {
        ACLMessage reply = original.createReply();
        reply.setPerformative(ACLMessage.INFORM);
        reply.setContent(content);
        send(reply);
    }

    @Override
    protected void takeDown() {
        System.out.println("[NavigationAgent] Shutting down: " + getAID().getName());
    }
}