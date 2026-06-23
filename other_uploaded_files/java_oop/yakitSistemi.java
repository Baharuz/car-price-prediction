
interface Arac{
    static final int MAX_HİZ = 120;
    String renk = "Mavi";
    void sur();
    void solaSagaDon();
}
public class yakitSistemi{
    private String yakitTipi="boş";
    yakitDoldur(yakitTipi){
        yakitTipi="Motorin";
        System.out.println("Yakıt tipi: "+yakitTipi);

    }
}
abstract class motorluArac implements Arac{
    boolean arizaKontrol(){
        return true;
    }
    this.yakitSistemi=new yakitSistemi();
    DisliSeti disliSeti=new DisliSeti();
    private int disliSayisi;
    vitesDegistir(int vites){
        this.disliSayisi=vites;
        System.out.println("Vites: "+disliSayisi);
    }
}
public class Otomobil extends motorluArac{
    @Override
    public void sur()
    {
        System.out.println("Otomobil sürülüyor.");
    }
    @Override
    public void solaSagaDon()
    {
        System.out.println("Otomobil sağa/sola dönüyor.");
    }
    public void motorsessiCikar(){
        System.out.println("Vroom Vroom");
    }
    private void yakitAl(){
        yakitSistemi.yakitDoldur();

}
public class Test{
    public static void main(String[] args){
        Otomobil myCar=new Otomobil();
        myCar.sur();
        myCar.solaSagaDon();
        myCar.motorsessiCikar();
        myCar.vitesDegistir(3);
    }
}