package com.ruoyi.system.mapper;

import java.util.ArrayList;
import java.util.List;
import com.ruoyi.system.domain.AnaPoint;
import org.springframework.stereotype.Component;

/**
 * 点Mapper接口
 * 
 * @author 于泽星
 * @date 2023-07-08
 */
@Component
public interface AnaPointMapper 
{
    /**
     * 查询点
     * 
     * @param id 点主键
     * @return 点
     */
    public AnaPoint selectAnaPointById(Long id);

    /**
     * 查询点列表
     * 
     * @param anaPoint 点
     * @return 点集合
     */
    public List<AnaPoint> selectAnaPointList(AnaPoint anaPoint);

    /**
     * 新增点
     * 
     * @param anaPoint 点
     * @return 结果
     */
    public int insertAnaPoint(AnaPoint anaPoint);

    /**
     * 修改点
     * 
     * @param anaPoint 点
     * @return 结果
     */
    public int updateAnaPoint(AnaPoint anaPoint);

    /**
     * 删除点
     * 
     * @param id 点主键
     * @return 结果
     */
    public int deleteAnaPointById(Long id);

    /**
     * 批量删除点
     * 
     * @param ids 需要删除的数据主键集合
     * @return 结果
     */
    public int deleteAnaPointByIds(Long[] ids);

    void saveList(ArrayList<AnaPoint> list);
}
