import { useEffect, useState } from "react";
import { AccessibilityInfo } from "react-native";

export function useReducaoDeMovimento(): boolean {
  const [reduzir, setReduzir] = useState(false);

  useEffect(() => {
    void AccessibilityInfo.isReduceMotionEnabled().then(setReduzir);
    const assinatura = AccessibilityInfo.addEventListener("reduceMotionChanged", setReduzir);
    return () => assinatura.remove();
  }, []);

  return reduzir;
}
