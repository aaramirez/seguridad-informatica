/* etiqueta.c: el binario en C de la tienda del curso «Seguridad informática».
 * Lee el nombre del destinatario por la entrada estándar e imprime la etiqueta de envío.
 * Tiene DOS fallas a propósito:
 *   1. copia la entrada a un búfer de 32 bytes sin mirar el largo (desbordamiento en la pila, caps. 3 a 5).
 *      Usa memcpy y no strcpy para que la entrada pueda llevar bytes cero, como una dirección de 64 bits;
 *      con strcpy la copia se cortaría en el primer cero;
 *   2. printf(nombre): el dato del usuario como cadena de formato (cap. 3).
 * abrir_bodega() nunca se llama: es el objetivo del primer exploit (ret2win).
 *
 * Solo en Linux (o WSL en Windows), y solo en tu computador:
 *   gcc -O0 -g -fno-stack-protector -z execstack -no-pie etiqueta.c -o etiqueta   (sin defensas)
 *   gcc -O2 -g etiqueta.c -o etiqueta-segura                                     (con las de serie)
 *   echo "Renata Ortiz" | ./etiqueta
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

void abrir_bodega(void) {
    puts("Acceso a la bodega concedido.");
    exit(0);
}

void imprimir_etiqueta(const char *entrada, size_t largo) {
    char nombre[32] = {0};               /* en ceros: una entrada corta queda terminada */
    memcpy(nombre, entrada, largo);      /* falla 1: no compara largo con sizeof nombre */
    printf("Enviar a: ");
    printf(nombre);                      /* falla 2: el usuario controla el formato */
    printf("\nPedido 59521 · Tienda Ejemplo\n");
}

int main(void) {
    static char entrada[256];
    ssize_t leido = read(0, entrada, sizeof entrada - 1);
    if (leido <= 0) {
        fprintf(stderr, "uso: echo \"nombre del destinatario\" | ./etiqueta\n");
        return 1;
    }
    if (entrada[leido - 1] == '\n')
        entrada[--leido] = '\0';
    imprimir_etiqueta(entrada, (size_t)leido);
    return 0;
}
