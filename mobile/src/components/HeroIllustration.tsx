import Svg, { Circle, G, Path, Rect } from 'react-native-svg';

/**
 * Hero illüstrasyonu (İstanbul silueti + aile + kalkan).
 * Geçici SVG. Figma'daki çizimi PNG/SVG olarak dışa aktarıp
 * assets/hero.png olarak koyarsanız <Image> ile değiştirebilirsiniz.
 */
export function HeroIllustration({ width = 340, height = 170 }: { width?: number; height?: number }) {
  const line = '#7FA79A';
  const skin = '#E6B394';
  return (
    <Svg width={width} height={height} viewBox="0 0 340 170">
      {/* güneş ve tepe */}
      <Circle cx="262" cy="38" r="26" fill="#D3E6DA" />
      <Path d="M0 120 C70 92 130 112 190 98 S290 74 340 100 V170 H0 Z" fill="#DCEBE3" />

      {/* sol binalar */}
      <G stroke={line} strokeWidth={1.6} fill="none">
        <Rect x="14" y="76" width="26" height="54" />
        <Path d="M20 88 H34 M20 98 H34" />
        <Path d="M48 130 V62 L66 46 L84 62 V130" />
        <Path d="M56 74 H76 M56 84 H76 M56 94 H76" />
        <Path d="M30 40 L35 34 L40 40 M38 40 L43 34 L48 40" />
        {/* minare ve kubbe */}
        <Path d="M104 128 V58 M100 62 L104 46 L108 62" />
        <Path d="M120 112 A26 26 0 0 1 172 112" />
        <Path d="M180 128 V64 M176 68 L180 52 L184 68" />
        {/* köprü */}
        <Path d="M226 128 V50 H234 V128 M306 128 V50 H314 V128" />
        <Path d="M230 56 Q270 102 310 56" />
        <Path d="M246 76 V116 M258 86 V116 M270 90 V116 M282 86 V116 M294 76 V116" />
        <Path d="M200 116 H330" />
      </G>

      {/* zemin ve su */}
      <Rect x="0" y="130" width="340" height="40" fill="#CFE3D8" />
      <Path d="M10 145 Q30 140 50 145 M190 150 H230 M270 140 H300" stroke={line} strokeWidth={1.4} />

      {/* çanta */}
      <Rect x="84" y="148" width="26" height="18" rx="4" fill="#3A7F78" />
      <Path d="M91 148 V143 H103 V148" stroke="#3A7F78" strokeWidth={2} fill="none" />

      {/* sol yetişkin */}
      <Path d="M122 170 V140 C122 122 132 112 145 112 C158 112 168 122 168 140 V170 Z" fill="#3E8476" />
      <Path d="M126 128 L112 146" stroke={skin} strokeWidth={6} strokeLinecap="round" />
      <Path d="M164 128 L176 146" stroke={skin} strokeWidth={6} strokeLinecap="round" />
      <Circle cx="145" cy="96" r="14" fill={skin} />
      <Path d="M131 94 C131 82 140 78 147 79 C156 79 160 86 159 92 C152 89 142 89 131 94 Z" fill="#1F3349" />

      {/* çocuk */}
      <Path d="M172 170 V152 C172 143 177 138 184 138 C191 138 196 143 196 152 V170 Z" fill="#F4F6F2" />
      <Circle cx="184" cy="126" r="10" fill={skin} />
      <Path d="M174 124 C174 116 180 114 185 114 C191 115 194 119 194 123 C188 121 181 121 174 124 Z" fill="#1F3349" />

      {/* sağ yetişkin */}
      <Path d="M200 170 V140 C200 122 210 112 223 112 C236 112 246 122 246 140 V170 Z" fill="#B9DCC6" />
      <Path d="M204 128 L194 146" stroke={skin} strokeWidth={6} strokeLinecap="round" />
      <Path d="M242 128 L252 146" stroke={skin} strokeWidth={6} strokeLinecap="round" />
      <Path d="M206 100 C206 82 214 76 223 76 C232 76 240 82 240 100 V116 H206 Z" fill="#1F3349" />
      <Circle cx="223" cy="99" r="12" fill={skin} />

      {/* kalkan */}
      <Path d="M296 118 L316 125 V140 C316 152 307 160 296 164 C285 160 276 152 276 140 V125 Z" fill="#3A7F78" />
      <Path d="M287 141 L294 148 L306 134" stroke="#FFFFFF" strokeWidth={3.5} fill="none" strokeLinecap="round" />
    </Svg>
  );
}
