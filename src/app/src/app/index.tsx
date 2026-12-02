import { useEffect, useState } from "react";
import { Text, View } from "react-native";

const API = process.env.EXPO_PUBLIC_API_URL;

export default function Index() {
  const [status, setStatus] = useState("verificando...");

  useEffect(() => {
    fetch(`${API}/health`)
      .then((r) => r.json())
      .then((d) => setStatus(JSON.stringify(d)))
      .catch((e) => setStatus("erro: " + e.message));
  }, []);

  return (
    <View style={{ flex: 1, justifyContent: "center", alignItems: "center" }}>
      <Text>API: {status}</Text>
    </View>
  );
}