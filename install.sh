#!/bin/bash
# Instalador del Auto-Checkout para Nagora Fitness
# Uso: curl -s https://raw.githubusercontent.com/nagorafitness/auto-checkout-virtuagym/main/install.sh | bash

echo "================================================"
echo "  AUTO-CHECKOUT NAGORA FITNESS - INSTALADOR"
echo "================================================"
echo ""
echo "1. Abriendo Chrome en la página de control de acceso..."
echo "   (Inicia sesión si es necesario)"
echo ""

# Crear el script de AutoCheckout
cat > /tmp/autocheckout_nagora.applescript << 'APPLESCRIPT'
tell application "Google Chrome"
    activate
    set URL of active tab of front window to "https://nagorafitness.virtuagym.com/visitorsregistration"
    delay 4
    set pageURL to URL of active tab of front window
    if pageURL does not contain "visitorsregistration" then
        display dialog "Error: No se pudo cargar la página. Inicia sesión manualmente." buttons ["OK"]
        return
    end if
    display notification "AutoCheckout iniciado. Se ejecuta cada 10 min." with title "Nagora Fitness"
    repeat
        execute active tab of front window javascript "
            (function(){
                var rows=document.querySelectorAll('#checkin_history_table tbody tr');
                var ids=[];
                rows.forEach(function(r){
                    var co=r.querySelector('td[data-content=\"checkout\"]');
                    if(co){
                        var t=co.textContent.trim();
                        if(!t){
                            var id=r.getAttribute('data-id');
                            if(id) ids.push(id);
                        }
                    }
                });
                if(ids.length>0){
                    var i=0;
                    function c(){
                        if(i>=ids.length) return;
                        fetch('/visitorsregistration',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded','X-Requested-With':'XMLHttpRequest'},body:'visit_action=check-out&id='+ids[i],credentials:'include'});
                        i++;
                        setTimeout(c,300);
                    }
                    c();
                }
            })();
        "
        delay 600
    end repeat
end tell
APPLESCRIPT

# Copiar al escritorio
cp /tmp/autocheckout_nagora.applescript ~/Desktop/AutoCheckout.applescript 2>/dev/null

echo "✅ Script preparado"
echo ""
echo "================================================"
echo "  INSTRUCCIONES:"
echo "================================================"
echo ""
echo "  PASO 1: Asegúrate de que Chrome está abierto"
echo "         y has iniciado sesión en Virtuagym"
echo ""
echo "  PASO 2: Ejecuta este comando en el Terminal:"
echo ""
echo "    osascript ~/Desktop/AutoCheckout.applescript"
echo ""
echo "  PASO 3: Déjalo correr. Se minimiza solo."
echo ""
echo "  Para DETENERLO: Cierra la ventana de Terminal"
echo "================================================"

# Ejecutar directamente
osascript /tmp/autocheckout_nagora.applescript &
